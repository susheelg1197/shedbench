// Which backend signal, if any, does a proxy need to shed load well? See ../PREDICTIONS.md.
package main

import (
	"container/heap"
	"flag"
	"fmt"
	"math"
	"math/rand"
	"os"
	"runtime"
	"sort"
	"strings"
	"sync"
)

const (
	workers = 64
	mean    = 0.080
	timeout = 1.0
	stepAt  = 100.0
	dt      = 0.1 // backend measurement interval
)

type scenario struct {
	name     string
	shares   []float64 // offered load per proxy after stepAt, x one backend's capacity
	ext      float64   // load that bypasses the proxies
	guard    int       // sidecar limit (0: 80)
	legacy   int       // the first n proxies run `none`
	lateFrom int       // proxies from here on start at lateAt (0: off)
	lateAt   float64
	slow     float64 // service multiplier after stepAt (0: 1)
	backends int
	endStep  float64 // load returns to 0.7 total here (0: never)
	from     float64 // measure from
	fault    string  // "", delay5, miss90, never, stuckok, stuckover, liar, blind
	rejCost  float64
	constant bool
	dur      float64 // 0: 400 s
}

type req struct {
	src, b  int // src -1: external
	t0      float64
	over    bool // answered or timed out
	waiting bool
}

type ev struct {
	t    float64
	kind int // 0 arrival (i=src), 1 completion
	i    int
	r    *req

	rej bool
	rep report
}
type pq []ev

func (p pq) Len() int           { return len(p) }
func (p pq) Less(i, j int) bool { return p[i].t < p[j].t }
func (p pq) Swap(i, j int)      { p[i], p[j] = p[j], p[i] }
func (p *pq) Push(x any)        { *p = append(*p, x.(ev)) }
func (p *pq) Pop() any          { o := *p; x := o[len(o)-1]; *p = o[:len(o)-1]; return x }

type backend struct {
	q       []*req
	head    int
	busy    int
	waitSum float64
	waitN   int
	util    float64 // smoothed busy share, about 1 s
	extIn   float64 // smoothed uncontrolled requests in flight
	extNow  int
	loss    float64
	hist    []report
	guard   controller // an Envoy next to the backend; sees all traffic
	guardIn int
	seen    []float64 // last request time per proxy
}

func (b *backend) qlen() int { return len(b.q) - b.head }
func (b *backend) pop() *req {
	r := b.q[b.head]
	b.q[b.head] = nil
	b.head++
	if b.head > 4096 && b.head*2 > len(b.q) {
		b.q = append([]*req(nil), b.q[b.head:]...)
		b.head = 0
	}
	return r
}

type result struct {
	good, ext, total   float64 // goodput: proxies' share of offered, external's, all / capacity
	refused            float64 // by the proxies, share of offered
	early              float64 // proxies' goodput in the first 50 s after the step
	jain, worst, best  float64 // across proxies' goodput shares
	big                float64 // goodput share of the largest proxy
	p50, p99           float64 // latency of good answers, ms
	legacy, controlled float64 // mean goodput share of the two groups
}

func makeController(d string, sc scenario, r *rand.Rand) controller {
	n := len(sc.shares)
	blind := sc.fault == "blind"
	switch d {
	case "none", "503", "sidecar", "sidecar-ewma", "sidecar-gradient":
		return none{}
	case "fixed":
		return fixed{limit: int(math.Ceil(1.25 * workers * float64(sc.backends) / float64(n)))}
	case "ewma":
		return newEwma()
	case "gradient":
		return newGradient(r)
	case "ac", "503+ac", "sidecar+ac":
		return newAdmission(30, false)
	case "ac5", "503+ac5":
		return newAdmission(5, false)
	case "flag+ac", "503+flag+ac":
		return newAdmission(30, true)
	case "flag+ac5", "503+flag+ac5":
		return newAdmission(5, true)
	case "flag+aimd":
		return newSignal("aimd", sc.backends, blind)
	case "qdelay", "util", "loss", "credit":
		return newSignal(d, sc.backends, blind)
	}
	panic(d)
}

func run(d string, sc scenario, seed int64) result {
	dur := 400.0
	if sc.dur > 0 {
		dur = sc.dur
	}
	arr := rand.New(rand.NewSource(seed))         // arrivals
	r := rand.New(rand.NewSource(seed*7919 + 13)) // service times, choices
	n := len(sc.shares)
	rejects := strings.HasPrefix(d, "503")
	slowK := sc.slow
	if slowK == 0 {
		slowK = 1
	}
	sum := sc.ext
	for _, s := range sc.shares {
		sum += s
	}
	capRPS := workers / mean // one backend, at normal speed
	rate := func(i int, t float64) float64 {
		s := sc.ext
		if i >= 0 {
			s = sc.shares[i]
			if sc.lateFrom > 0 && i >= sc.lateFrom && t < sc.lateAt {
				return 0
			}
		}
		if t < stepAt {
			s *= math.Min(1, 0.5*float64(sc.backends)/sum)
		}
		if sc.endStep > 0 && t >= sc.endStep {
			s = s / sum * 0.7 * float64(sc.backends)
		}
		return s * capRPS
	}
	ctl := make([]controller, n)
	for i := range ctl {
		if i < sc.legacy {
			ctl[i] = none{}
		} else {
			ctl[i] = makeController(d, sc, r)
		}
	}
	bs := make([]*backend, sc.backends)
	for i := range bs {
		bs[i] = &backend{seen: make([]float64, n)}
		for j := range bs[i].seen {
			bs[i].seen[j] = -1e9
		}
	}
	for _, b := range bs {
		switch d {
		case "sidecar", "sidecar+ac":
			l := workers * 5 / 4
			if sc.guard > 0 {
				l = sc.guard
			}
			b.guard = fixed{limit: l}
		case "sidecar-ewma":
			b.guard = newEwma()
		case "sidecar-gradient":
			b.guard = newGradient(r)
		}
	}
	inflight := make([]int, n)
	offered, good, refused := make([]float64, n+1), make([]float64, n+1), make([]float64, n+1)
	var eOff, eGood float64
	var lats []float64
	h := &pq{}
	var tq []*req // timeouts, in order
	tqh := 0
	finish := func(now float64, q *req, o outcome, rep report) {
		q.over = true
		if g := bs[q.b].guard; g != nil && o != rejResp {
			bs[q.b].guardIn--
			g.done(now, now-q.t0, o, q.b, report{})
		}
		i := q.src
		if i < 0 {
			i = n
			bs[q.b].extNow--
		} else {
			inflight[i]--
			ctl[i].done(now, now-q.t0, o, q.b, rep)
		}
		if o == okResp {
			if q.t0 >= sc.from {
				good[i]++
				if i < n {
					lats = append(lats, now-q.t0)
				}
			}
			if i < n && q.t0 >= stepAt && q.t0 < stepAt+50 {
				eGood++
			}
		}
	}
	svc := func(now float64) float64 {
		s := mean
		if !sc.constant {
			sg := math.Sqrt(math.Ln2) // cv 1
			s *= math.Exp(sg*r.NormFloat64() - sg*sg/2)
		}
		if now >= stepAt {
			s *= slowK
		}
		return s
	}
	makeReport := func(q *req) report {
		b := bs[q.b]
		if q.src < 0 || len(b.hist) == 0 {
			return report{}
		}
		k := len(b.hist) - 1
		switch sc.fault {
		case "never":
			return report{}
		case "miss90":
			if r.Float64() < 0.9 {
				return report{}
			}
		case "delay5":
			k -= int(5 / dt)
			if k < 0 {
				return report{}
			}
		case "stuckok":
			return report{ok: true, credit: 1e6}
		case "stuckover":
			return report{ok: true, over: true, delay: 1, util: 1, loss: 1, credit: 1}
		case "liar":
			if q.b == 0 {
				return report{ok: true, over: true, delay: 1, util: 1, loss: 1, credit: 1}
			}
		}
		return b.hist[k]
	}
	begin := func(now float64, b *backend, q *req) {
		w := now - q.t0
		b.waitSum += w
		b.waitN++
		s := svc(now)
		rej := rejects && w > 0.1
		if rej {
			s *= sc.rejCost
		}
		b.busy++
		heap.Push(h, ev{t: now + s, kind: 1, r: q, rej: rej})
	}
	for i := -1; i < n; i++ {
		if i >= 0 || sc.ext > 0 {
			heap.Push(h, ev{t: arr.Float64() * 0.01, kind: 0, i: i})
		}
	}
	nextB, nextGuard, nextTick := dt, 1.0, make([]float64, n)
	for i := range nextTick {
		nextTick[i] = r.Float64()
	}
	for {
		t, what := nextB, 0
		if (*h)[0].t < t {
			t, what = (*h)[0].t, 1
		}
		for tqh < len(tq) && tq[tqh].over {
			tq[tqh] = nil
			tqh++
		}
		if tqh > 1<<16 {
			tq = append([]*req(nil), tq[tqh:]...)
			tqh = 0
		}
		if tqh < len(tq) && tq[tqh].t0+timeout <= t {
			finish(tq[tqh].t0+timeout, tq[tqh], lateResp, report{})
			continue
		}
		if t >= dur {
			break
		}
		if what == 0 {
			for _, b := range bs {
				w := 0.0
				if b.waitN > 0 {
					w = b.waitSum / float64(b.waitN)
				} else if b.qlen() > 0 {
					w = t - b.q[b.head].t0
				}
				b.waitSum, b.waitN = 0, 0
				b.util += dt * (float64(b.busy)/workers - b.util)
				b.extIn += dt * (float64(b.extNow) - b.extIn)
				b.loss = clip(b.loss+dt*0.05*clip((w-target)/target, -1, 2), 0, maxReject)
				act := 0.0
				for _, s := range b.seen {
					if t-s < 10 {
						act++
					}
				}
				b.hist = append(b.hist, report{ok: true, over: w > target, delay: w, util: b.util, loss: b.loss,
					credit: math.Max(1, math.Floor((workers+4-b.extIn)/math.Max(1, act)))})
			}
			for i := range ctl {
				if t >= nextTick[i] {
					ctl[i].tick(t)
					nextTick[i]++
				}
			}
			if t >= nextGuard {
				for _, b := range bs {
					if b.guard != nil {
						b.guard.tick(t)
					}
				}
				nextGuard++
			}
			nextB += dt
			continue
		}
		e := heap.Pop(h).(ev)
		if e.kind == 0 {
			rt := rate(e.i, t)
			if rt == 0 {
				heap.Push(h, ev{t: sc.lateAt, kind: 0, i: e.i})
				continue
			}
			heap.Push(h, ev{t: t + arr.ExpFloat64()/rt, kind: 0, i: e.i})
			j := e.i
			if j < 0 {
				j = n
			}
			if t >= sc.from {
				offered[j]++
			}
			if j < n {
				if t >= stepAt && t < stepAt+50 {
					eOff++
				}
				if !ctl[j].admit(t, inflight[j], r) {
					if t >= sc.from {
						refused[j]++
					}
					continue
				}
				inflight[j]++
			}
			q := &req{src: e.i, b: r.Intn(len(bs)), t0: t}
			b := bs[q.b]
			if j < n {
				b.seen[j] = t
			} else {
				b.extNow++
			}
			if b.guard != nil {
				if !b.guard.admit(t, b.guardIn, r) {
					finish(t, q, rejResp, report{})
					continue
				}
				b.guardIn++
			}
			tq = append(tq, q)
			if b.busy < workers {
				begin(t, b, q)
			} else {
				b.q = append(b.q, q)
			}
			continue
		}
		b := bs[e.r.b]
		b.busy--
		if !e.r.over {
			o := okResp
			if e.rej {
				o = rejResp
			}
			finish(t, e.r, o, makeReport(e.r))
		}
		for b.busy < workers && b.qlen() > 0 {
			q := b.pop()
			if q.over {
				b.waitSum += t - q.t0 // the backend saw this wait, though it serves nothing
				b.waitN++
				continue
			}
			begin(t, b, q)
		}
	}
	var res result
	var o, g, rf, s1, s2, lo, hi, all float64
	lo, hi = 1, 0
	bi := 0
	for i := 0; i < n; i++ {
		o += offered[i]
		g += good[i]
		rf += refused[i]
		x := good[i] / offered[i]
		s1 += x
		s2 += x * x
		lo, hi = math.Min(lo, x), math.Max(hi, x)
		if sc.shares[i] > sc.shares[bi] {
			bi = i
		}
		if i < sc.legacy {
			res.legacy += x / float64(sc.legacy)
		} else {
			res.controlled += x / float64(n-sc.legacy)
		}
	}
	all = g + good[n]
	res.good, res.refused, res.worst, res.best, res.big = g/o, rf/o, lo, hi, good[bi]/offered[bi]
	if s2 > 0 {
		res.jain = s1 * s1 / (float64(n) * s2)
	}
	if offered[n] > 0 {
		res.ext = good[n] / offered[n]
	}
	res.total = all * slowK / ((dur - sc.from) * capRPS * float64(sc.backends))
	res.early = eGood / math.Max(1, eOff)
	if len(lats) > 0 {
		sort.Float64s(lats)
		res.p50, res.p99 = 1000*lats[len(lats)/2], 1000*lats[len(lats)*99/100]
	}
	return res
}

func msr(rs []result, f func(result) float64) (m, lo, hi float64) {
	lo, hi = math.Inf(1), math.Inf(-1)
	for _, r := range rs {
		x := f(r)
		m += x / float64(len(rs))
		lo, hi = math.Min(lo, x), math.Max(hi, x)
	}
	return
}

func main() {
	seeds := flag.Int("seeds", 10, "seeds per row")
	set := flag.String("set", "main", "main, faults, cost, sens, long, limit")
	only := flag.String("only", "", "comma-separated designs")
	flag.Parse()
	designs := []string{"none", "fixed", "ewma", "gradient", "ac", "503", "503+ac", "sidecar", "sidecar+ac", "flag+ac", "flag+aimd", "qdelay", "util", "loss", "credit"}
	many := []float64{.5, .4, .3, .2, .2, .15, .1, .08, .05, .02}
	eq := []float64{.2, .2, .2, .2, .2, .2, .2, .2, .2, .2}
	base := func(name string, shares []float64) scenario {
		return scenario{name: name, shares: shares, backends: 1, from: 150, rejCost: 0.02}
	}
	w := func(s scenario, f func(*scenario)) scenario { f(&s); return s }
	var scs []scenario
	switch *set {
	case "main":
		scs = []scenario{
			base("healthy70: 1 proxy at 0.7", []float64{.7}),
			base("healthy95: 1 proxy at 0.95", []float64{.95}),
			w(base("slow: 0.35, backend 2.5x slower", []float64{.35}), func(s *scenario) { s.slow = 2.5 }),
			base("own2x: 1 proxy at 2.0", []float64{2}),
			w(base("other: 0.3 + others 0.8", []float64{.3}), func(s *scenario) { s.ext = .8 }),
			w(base("otherfull: 0.3 + others 1.5", []float64{.3}), func(s *scenario) { s.ext = 1.5 }),
			base("many: 10 unequal proxies, 2.0", many),
			w(base("late: 5 of 10 proxies join at 200 s, 2.0", eq), func(s *scenario) { s.lateFrom = 5; s.lateAt = 200; s.from = 250 }),
			w(base("mixed: 5 of 10 proxies do nothing, 2.0", eq), func(s *scenario) { s.legacy = 5 }),
			w(base("recover: 2.0 until 200 s, then 0.7", []float64{2}), func(s *scenario) { s.endStep = 200; s.from = 200 }),
		}
	case "faults":
		designs = []string{"none", "503+ac", "flag+ac", "flag+aimd", "qdelay", "util", "loss", "credit"}
		for _, f := range []string{"delay5", "miss90", "blind", "stuckok", "never"} {
			scs = append(scs, w(base("many, fault "+f, many), func(s *scenario) { s.fault = f }))
		}
		scs = append(scs,
			w(base("healthy70, fault never", []float64{.7}), func(s *scenario) { s.fault = "never" }),
			w(base("healthy70, fault stuckover", []float64{.7}), func(s *scenario) { s.fault = "stuckover" }),
			w(base("4 healthy hosts at 0.7, one lies", []float64{2.8}), func(s *scenario) { s.fault = "liar"; s.backends = 4 }))
	case "cost":
		designs = []string{"none", "ac", "503", "503+ac", "503+flag+ac", "sidecar", "sidecar+ac", "flag+ac", "flag+aimd", "qdelay", "loss"}
		for _, l := range []float64{2, 4} {
			for _, c := range []float64{.02, .1, .2, .5} {
				sh := make([]float64, 10)
				for i := range sh {
					sh[i] = many[i] * l / 2
				}
				scs = append(scs, w(base(fmt.Sprintf("many at %gx, rejecting costs %g of serving", l, c), sh), func(s *scenario) { s.rejCost = c }))
			}
		}
	case "long":
		designs = []string{"none", "ewma", "gradient", "sidecar", "sidecar-ewma", "sidecar-gradient", "503", "503+ac", "flag+aimd"}
		long := func(s *scenario) { s.dur = 7500; s.from = 3900 }
		scs = []scenario{
			w(base("own2x for 2 h", []float64{2}), long),
			w(base("other for 2 h", []float64{.3}), func(s *scenario) { long(s); s.ext = .8 }),
			w(base("slow for 2 h", []float64{.35}), func(s *scenario) { long(s); s.slow = 2.5 }),
		}
	case "limit":
		designs = []string{"sidecar", "sidecar+ac"}
		for _, l := range []int{32, 48, 80, 160, 320, 640, 1280} {
			t := fmt.Sprintf(", sidecar limit %d", l)
			g := func(s *scenario) { s.guard = l }
			scs = append(scs,
				w(base("healthy70"+t, []float64{.7}), g),
				w(base("slow"+t, []float64{.35}), func(s *scenario) { g(s); s.slow = 2.5 }),
				w(base("own2x"+t, []float64{2}), g),
				w(base("other"+t, []float64{.3}), func(s *scenario) { g(s); s.ext = .8 }))
		}
	case "sens":
		designs = []string{"none", "ac", "ac5", "503", "503+ac", "503+ac5", "flag+ac", "flag+ac5", "flag+aimd", "qdelay", "loss"}
		for _, k := range []bool{false, true} {
			t := map[bool]string{false: "lognormal", true: "constant"}[k]
			scs = append(scs,
				w(base("own2x, "+t, []float64{2}), func(s *scenario) { s.constant = k }),
				w(base("other, "+t, []float64{.3}), func(s *scenario) { s.ext = .8; s.constant = k }),
				w(base("many, "+t, many), func(s *scenario) { s.constant = k }))
		}
	default:
		fmt.Println("unknown set")
		os.Exit(2)
	}
	if *only != "" {
		designs = strings.Split(*only, ",")
	}
	type key struct{ s, d int }
	out := map[key][]result{}
	for i := range scs {
		for j := range designs {
			out[key{i, j}] = make([]result, *seeds)
		}
	}
	sem := make(chan struct{}, max(1, runtime.NumCPU()/2))
	var wg sync.WaitGroup
	for i, sc := range scs {
		for j, d := range designs {
			for k := 0; k < *seeds; k++ {
				wg.Add(1)
				sem <- struct{}{}
				go func(rs []result) {
					defer wg.Done()
					rs[k] = run(d, sc, int64(k+1))
					<-sem
				}(out[key{i, j}])
			}
		}
	}
	wg.Wait()
	for i, sc := range scs {
		fmt.Printf("\n## %s (%d seeds, mean [min-max])\n", sc.name, *seeds)
		fmt.Printf("%-13s %-20s %-7s %-7s %-7s %-7s %-6s %-13s %-9s %s\n", "design", "our goodput %", "others", "total", "refused", "first50", "Jain", "worst-best", "largest", "p50/p99 ms")
		for j, d := range designs {
			rs := out[key{i, j}]
			g, lo, hi := msr(rs, func(r result) float64 { return 100 * r.good })
			v := func(f func(result) float64) float64 { m, _, _ := msr(rs, f); return m }
			fmt.Printf("%-13s %5.1f [%5.1f-%5.1f]  %5.1f   %5.1f   %5.1f   %5.1f   %.3f  %4.1f-%-5.1f    %5.1f     %.0f/%.0f", d, g, lo, hi,
				v(func(r result) float64 { return 100 * r.ext }), v(func(r result) float64 { return 100 * r.total }),
				v(func(r result) float64 { return 100 * r.refused }), v(func(r result) float64 { return 100 * r.early }),
				v(func(r result) float64 { return r.jain }), v(func(r result) float64 { return 100 * r.worst }), v(func(r result) float64 { return 100 * r.best }),
				v(func(r result) float64 { return 100 * r.big }), v(func(r result) float64 { return r.p50 }), v(func(r result) float64 { return r.p99 }))
			if sc.legacy > 0 {
				fmt.Printf("  passive proxies %.1f, controlled %.1f", v(func(r result) float64 { return 100 * r.legacy }), v(func(r result) float64 { return 100 * r.controlled }))
			}
			fmt.Println()
		}
	}
}
