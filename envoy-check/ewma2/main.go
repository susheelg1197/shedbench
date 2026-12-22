// Event simulation of the probe-free EWMA controller in Envoy PR 47989 at commit 8779f4b,
// plus an optional "cut is the probe" change (fix=true). Quantiles are exact, not circllhist.
package main

import (
	"container/heap"
	"encoding/json"
	"fmt"
	"math"
	"math/rand"
	"os"
	"sort"
	"strings"
	"sync"
)

// thresholds (fix only)
var cutK, raiseK, rttCut, rttRaise = 0.85, 1.15, 0.9, 1.1

// third: reset only if the RTT fell by less than a third of the cut fraction
var third bool

// external load on the same backend, as a fraction of 64 workers (bypasses the limiter)
var ext = func(float64) float64 { return 0 }

// timeout for goodput (s)
var timeout = 1.0

type ctl struct {
	fix                     bool
	min, max, est, base     float64
	limit, inflight, peak   int
	wc                      int
	s, pend                 []float64
	pendSince, pendEl, last float64
	refLimit, refRTT        float64 // fix: limit and RTT before the current run of cuts
	queueUntil              float64 // fix: no upward baseline drift until then
	rebases, queueVerdicts  int
	hintOver, hintTot       int  // this window's responses marked overloaded by the backend, and all
	hintFrozen              bool // backend hint: no upward baseline moves this window
}

// hint: the backend marks responses sent while its queue is non-empty, and a window
// where most responses are marked freezes upward baseline moves.
var hint bool

func newCtl(initial int, fix bool) *ctl {
	return &ctl{fix: fix, min: 3, max: 1000, est: float64(initial), limit: initial, pendSince: -1e9}
}

func med(a []float64) float64 {
	if len(a) == 0 {
		return math.NaN()
	}
	sort.Float64s(a)
	return a[(len(a)-1)/2]
}

func (c *ctl) baseline(x, el, now float64) {
	const H, fast = 300.0, 30.0
	if c.wc < 10 {
		c.wc++
		c.base += (x - c.base) / float64(c.wc)
		return
	}
	if c.hintFrozen && x > c.base {
		return // the backend says it is overloaded
	}
	if c.fix && x > c.base && now < c.queueUntil {
		return // recent evidence says the extra latency is our own queueing
	}
	d := el
	if c.base > 2*x {
		d += math.Min(el, H*math.Log2((c.base-x)/x)/fast) * (fast - 1)
	}
	c.base += -math.Expm1(-math.Ln2*d/H) * (x - c.base)
}

func (c *ctl) window(now float64) {
	el := now - c.last
	c.last = now
	c.hintFrozen = hint && c.hintTot > 0 && 2*c.hintOver > c.hintTot
	c.hintOver, c.hintTot = 0, 0
	hasDemand := float64(c.peak) >= c.est/2
	c.peak = c.inflight
	n := len(c.s)
	enough := n >= 10
	if enough || (!hasDemand && now-c.pendSince >= 30) {
		c.pend, c.pendEl = nil, 0
	}
	if n == 0 {
		return
	}
	obs, bel := c.s, el
	if !enough {
		if len(c.pend) == 0 {
			c.pendSince = now
		}
		c.pend = append(c.pend, c.s...)
		c.s = c.s[:0]
		c.pendEl += el
		if len(c.pend) < 10 {
			return
		}
		obs, bel = c.pend, c.pendEl
		c.pendEl = 0
	}
	x := math.Max(1e-6, med(obs))
	if enough {
		c.s = c.s[:0]
	} else {
		c.pend = nil
	}
	if c.fix && c.wc >= 10 {
		if c.est <= cutK*c.refLimit {
			// The limit fell 15% since refRTT was measured. Did the latency follow it down?
			intrinsic := x >= rttCut*c.refRTT
			if third {
				intrinsic = (c.refRTT-x)/c.refRTT < (1-c.est/c.refLimit)/3
			}
			if intrinsic && c.hintFrozen {
				intrinsic = false // the backend says it is overloaded: trust it over the probe
			}
			if intrinsic {
				c.base = x // not our queueing: the backend itself got slower
				c.queueUntil = 0
				c.rebases++
			} else {
				c.queueUntil = math.Inf(1)
				c.queueVerdicts++
			}
			c.refLimit, c.refRTT = c.est, x
		} else if c.est >= raiseK*c.refLimit && c.refLimit > 0 {
			// The limit rose 15%. If the latency rose with it, that is our own queueing.
			if x >= rttRaise*c.refRTT {
				c.queueUntil = math.Inf(1)
				c.queueVerdicts++
			}
			c.refLimit, c.refRTT = c.est, x
		} else if c.refLimit == 0 {
			c.refLimit, c.refRTT = c.est, x
		}
	}
	c.baseline(x, bel, now)
	g := math.Min(1, math.Max(.5, c.base*1.25/x))
	if !hasDemand {
		return
	}
	t := c.est*g + math.Min(4, c.est*.25)
	c.est = math.Min(c.max, math.Max(c.min, c.est+.2*(t-c.est)))
	c.limit = int(c.est)
}

type ev struct {
	t, start float64
	ext      bool
}
type pq []ev

func (p pq) Len() int           { return len(p) }
func (p pq) Less(i, j int) bool { return p[i].t < p[j].t }
func (p pq) Swap(i, j int)      { p[i], p[j] = p[j], p[i] }
func (p *pq) Push(x any)        { *p = append(*p, x.(ev)) }
func (p *pq) Pop() any          { o := *p; x := o[len(o)-1]; *p = o[:len(o)-1]; return x }

type res struct {
	ref, tot, lim []int
	rtt           []float64 // admitted RTTs completed in the last 10 minutes
	good, offered int       // last hour: completed within timeout, offered (ours)
	c             *ctl
}

// mean: mean service time (s). load(t): offered load as a fraction of 64 workers. slow(t): service-time multiplier.
func run(tr []float64, seed int64, workers, initial int, mean float64, load, slow func(float64) float64, dur float64, fix bool) res {
	r := rand.New(rand.NewSource(seed))
	tm := 0.0
	for _, v := range tr {
		tm += v / float64(len(tr))
	}
	c := newCtl(initial, fix)
	var running pq
	var q []ev
	n := int(dur)
	o := res{ref: make([]int, n+1), tot: make([]int, n+1), lim: make([]int, n+1), c: c}
	start := func(now, arr float64, x bool) {
		heap.Push(&running, ev{now + tr[r.Intn(len(tr))]/tm*mean*slow(now), arr, x})
	}
	next, tick := 0.0, 1.0
	nextExt := math.Inf(1)
	if ext(0) > 0 || ext(dur/2) > 0 {
		nextExt = 0
	}
	for {
		t := math.Min(math.Min(next, tick), nextExt)
		if len(running) > 0 && running[0].t <= t {
			e := heap.Pop(&running).(ev)
			if !e.ext {
				c.inflight--
				c.s = append(c.s, e.t-e.start)
				c.hintTot++
				if len(q) > 0 {
					c.hintOver++
				}
				if e.t >= dur-600 {
					o.rtt = append(o.rtt, e.t-e.start)
				}
				if e.start >= dur-3600 && e.t-e.start <= timeout {
					o.good++
				}
			}
			for len(q) > 0 {
				a := q[0]
				q = q[1:]
				if e.t-a.start > timeout {
					// The backend drops requests that waited too long in its queue.
					if !a.ext {
						c.inflight--
					}
					continue
				}
				start(e.t, a.start, a.ext)
				break
			}
			continue
		}
		if nextExt <= t && nextExt < dur {
			if len(running) < workers {
				start(t, t, true)
			} else {
				q = append(q, ev{0, t, true})
			}
			if l := ext(t); l > 0 {
				nextExt += r.ExpFloat64() * mean / (l * float64(workers))
			} else {
				nextExt += 1
			}
			continue
		}
		if t >= dur {
			return o
		}
		if tick <= next {
			c.window(tick)
			o.lim[int(tick+.5)] = c.limit
			tick++
			continue
		}
		o.tot[int(t)]++
		if t >= dur-3600 {
			o.offered++
		}
		if c.inflight >= c.limit {
			o.ref[int(t)]++
		} else {
			c.inflight++
			c.peak = max(c.peak, c.inflight)
			if len(running) < workers {
				start(t, t, false)
			} else {
				q = append(q, ev{0, t, false})
			}
		}
		next += r.ExpFloat64() * mean / (load(t) * float64(workers))
	}
}

func pct(o res, a, b int) float64 {
	x, y := 0, 0
	for i := a; i < b && i < len(o.tot); i++ {
		x += o.ref[i]
		y += o.tot[i]
	}
	if y == 0 {
		return 0
	}
	return 100 * float64(x) / float64(y)
}

// seconds after `from` until every later 10 s block up to `to` refuses under 1%
func settle(o res, from, to int) float64 {
	last := from
	for i := from; i+10 <= to; i += 10 {
		if pct(o, i, i+10) >= 1 {
			last = i + 10
		}
	}
	return float64(last - from)
}

type job struct {
	name       string
	tr         []float64
	mean       float64
	load, slow func(float64) float64
	dur        float64
	initial    int
	extLoad    func(float64) float64
	report     func(o res) string
}

func runAll(js []job) {
	nSeeds := 3
	if v := os.Getenv("SEEDS"); v != "" {
		fmt.Sscanf(v, "%d", &nSeeds)
	}
	for _, j := range js {
		if f := os.Getenv("ONLY"); f != "" && !strings.Contains(j.name, f) {
			continue
		}
		modes := []int{0, 1, 2}
		if os.Getenv("HINT") != "" {
			modes = []int{0, 1, 3, 4}
		}
		for _, mode := range modes {
			fix := mode == 1 || mode == 2 || mode == 4
			third = mode == 2
			hint = mode >= 3
			ext = func(float64) float64 { return 0 }
			if j.extLoad != nil {
				ext = j.extLoad
			}
			out := make([]string, nSeeds)
			var wg sync.WaitGroup
			for s := 0; s < nSeeds; s++ {
				wg.Add(1)
				go func() {
					defer wg.Done()
					o := run(j.tr, int64(s+1), 64, j.initial, j.mean, j.load, j.slow, j.dur, fix)
					out[s] = j.report(o) + fmt.Sprintf(" [rebase %d, queue %d]", o.c.rebases, o.c.queueVerdicts)
				}()
			}
			wg.Wait()
			tag := []string{"8779f4b", "rule0.9", "third  ", "hint   ", "both   "}[mode]
			for s, l := range out {
				fmt.Printf("%-34s %s seed %d: %s\n", j.name, tag, s+1, l)
			}
		}
	}
}

func main() {
	b, err := os.ReadFile("../envoy-remedy/trace.json")
	if err != nil {
		panic(err)
	}
	T := map[string][]float64{}
	if err := json.Unmarshal(b, &T); err != nil {
		panic(err)
	}
	var ks []string
	for k := range T {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	constant := []float64{1}
	one := func(float64) float64 { return 1 }
	at := func(v float64) func(float64) float64 { return func(float64) float64 { return v } }
	if v := os.Getenv("TH"); v != "" {
		fmt.Sscanf(v, "%g,%g,%g,%g", &cutK, &raiseK, &rttCut, &rttRaise)
	}
	which := "all"
	if len(os.Args) > 1 {
		which = os.Args[1]
	}
	var js []job
	if which == "all" || which == "step" || which == "sens" {
		for _, tr := range [][]float64{constant, T[ks[0]]} {
			js = append(js, job{name: "step x2.5 at 600s, 35% load, 80ms", tr: tr, mean: .08, load: at(.35),
				slow: func(t float64) float64 {
					if t >= 600 {
						return 2.5
					}
					return 1
				}, dur: 1800, initial: 3,
				report: func(o res) string {
					return fmt.Sprintf("limit@590 %4d @660 %4d @1790 %4d; refused 600-900s %5.1f%%; settle %4.0fs",
						o.lim[590], o.lim[660], o.lim[1790], pct(o, 600, 900), settle(o, 600, 1800))
				}})
		}
	}
	if which == "all" || which == "over" || which == "sens" {
		js = append(js, job{name: "2x load from 300s for 2h, 80ms", tr: constant, mean: .08,
			load: func(t float64) float64 {
				if t >= 300 {
					return 2
				}
				return .5
			}, slow: one, dur: 7500, initial: 3,
			report: func(o res) string {
				return fmt.Sprintf("limit@1800 %4d @3600 %4d @7490 %4d; admitted median RTT last 10 min %6.0f ms (unloaded 80)",
					o.lim[1800], o.lim[3600], o.lim[7490], 1000*med(o.rtt))
			}})
	}
	if which == "all" || which == "steady" {
		for _, m := range []float64{.08, 1, 10} {
			for _, tr := range [][]float64{constant, T[ks[1]]} {
				js = append(js, job{name: fmt.Sprintf("steady 70%%, %gs", m), tr: tr, mean: m, load: at(.7), slow: one,
					dur: 1800 + 120*m, initial: 3,
					report: func(o res) string {
						d := len(o.tot) - 1
						return fmt.Sprintf("limit end %4d; refused last 10 min %5.1f%%; time to <1%% refused %5.0fs",
							o.lim[d-10], pct(o, d-600, d), settle(o, 0, d))
					}})
			}
		}
	}
	if which == "shared" {
		for _, sc := range []struct {
			n         string
			our, extl float64
		}{{"S1 ours 0.5 + ext 1.5", .5, 1.5}, {"S2 ours 0.2 + ext 1.8", .2, 1.8}, {"S3 ours 1.0 + ext 1.0", 1, 1}, {"S4 ours 1.0 + ext 0.5", 1, .5}, {"S5 ours 0.7 + ext 0.5", .7, .5}, {"S6 ours 0.3 + ext 0.8", .3, .8}, {"S7 ours 0.4 + ext 0.7", .4, .7}, {"S8 ours 0.2 + ext 0.9", .2, .9}} {
			sc := sc
			js = append(js, job{name: sc.n, tr: constant, mean: .08, load: func(t float64) float64 {
				if t >= 300 {
					return sc.our
				}
				return sc.our / 4
			}, extLoad: func(t float64) float64 {
				if t >= 300 {
					return sc.extl
				}
				return sc.extl / 4
			}, slow: one, dur: 7500, initial: 3, report: func(o res) string {
				d := len(o.tot) - 1
				return fmt.Sprintf("limit end %4d; our goodput last hour %5.1f%%; our admitted median last 10 min %6.0f ms", o.lim[d-10], 100*float64(o.good)/float64(o.offered), 1000*med(o.rtt))
			}})
		}
	}
	if which == "rev" {
		over := func(t float64) float64 {
			if t >= 300 {
				return 2
			}
			return .5
		}
		js = append(js,
			job{name: "B1 overload, 10 s constant", tr: constant, mean: 10, load: over, slow: one, dur: 9000, initial: 3, report: func(o res) string {
				d := len(o.tot) - 1
				return fmt.Sprintf("limit end %4d; admitted median last 10 min %6.1f s; refused last 30 min %4.1f%%", o.lim[d-10], med(o.rtt), pct(o, d-1800, d))
			}},
			job{name: "B2 drift 1x->2x over 1800 s, 35%", tr: constant, mean: .08, load: at(.35), slow: func(t float64) float64 { return 1 + math.Min(1, t/1800) }, dur: 2400, initial: 3, report: func(o res) string {
				return fmt.Sprintf("limit@1790 %4d; refused 300-2400 %5.2f%%", o.lim[1790], pct(o, 300, 2400))
			}})
	}
	if which == "adv" {
		step := func(at, k float64) func(float64) float64 {
			return func(t float64) float64 {
				if t >= at {
					return k
				}
				return 1
			}
		}
		over := func(t float64) float64 {
			if t >= 300 {
				return 2
			}
			return .5
		}
		ovRep := func(o res) string {
			d := len(o.tot) - 1
			return fmt.Sprintf("limit@1790 %4d end %4d; admitted median last 10 min %6.0f ms; refused last 10 min %4.1f%%", o.lim[1790], o.lim[d-10], 1000*med(o.rtt), pct(o, d-600, d))
		}
		js = append(js,
			job{name: "A1 overload, backend x2 at 1800", tr: constant, mean: .08, load: over, slow: step(1800, 2), dur: 3600, initial: 3, report: ovRep},
			job{name: "A2 overload->35%, x2.5 at 2400", tr: constant, mean: .08, load: func(t float64) float64 {
				if t >= 300 && t < 1500 {
					return 2
				}
				return .35
			}, slow: step(2400, 2.5), dur: 3600, initial: 3, report: func(o res) string {
				return fmt.Sprintf("limit@2390 %4d @2460 %4d; refused 2400-2700 %5.1f%%; settle %4.0fs", o.lim[2390], o.lim[2460], pct(o, 2400, 2700), settle(o, 2400, 3600))
			}},
			job{name: "A3 overload, Alibaba trace", tr: T[ks[2]], mean: .08, load: over, slow: one, dur: 7500, initial: 3, report: ovRep},
			job{name: "A4 overload, 1 s constant", tr: constant, mean: 1, load: over, slow: one, dur: 7500, initial: 3, report: ovRep},
			job{name: "A5 backend 2.5x faster at 600", tr: constant, mean: .08, load: at(.35), slow: step(600, .4), dur: 1800, initial: 3, report: func(o res) string {
				return fmt.Sprintf("limit@590 %4d @1790 %4d; refused 600-1800 %5.2f%%", o.lim[590], o.lim[1790], pct(o, 600, 1800))
			}})
	}
	runAll(js)
}
