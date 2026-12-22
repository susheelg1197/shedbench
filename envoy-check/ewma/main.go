// Event simulation of the probe-free EWMA controller proposed in Envoy PR 47989.
// The controller is a port of ewma_controller.cc; quantiles are exact instead of circllhist's.
package main

import (
	"container/heap"
	"encoding/json"
	"fmt"
	"math"
	"math/rand"
	"os"
	"sort"
	"sync"
)

// pool lets the limit update from the baseline's pooled batch (candidate fix)
var pool bool

// mean response time in seconds
var MEAN = 0.08

type ctl struct {
	min, max, est, base       float64
	limit, inflight, peak, wc int
	s, pend                   []float64
	poolPeak                  int
	pendSince, pendEl         float64
}

func newCtl(initial int) *ctl {
	return &ctl{min: 3, max: 1000, est: float64(initial), limit: initial, pendSince: -1e9}
}

func med(a []float64) float64 { sort.Float64s(a); return a[(len(a)-1)/2] }

func (c *ctl) baseline(x, el float64) {
	const H, fast = 300.0, 30.0
	if c.wc < 10 {
		c.wc++
		c.base += (x - c.base) / float64(c.wc)
		return
	}
	d := el
	if c.base > 2*x {
		d += math.Min(el, H*math.Log2((c.base-x)/x)/fast) * (fast - 1)
	}
	c.base += -math.Expm1(-math.Ln2*d/H) * (x - c.base)
}

func (c *ctl) window(now float64) {
	peak, n, el := c.peak, len(c.s), 1.0
	c.peak = c.inflight
	enough := n >= 10
	c.poolPeak = max(c.poolPeak, peak)
	if enough || now-c.pendSince >= 30 {
		c.pend, c.pendEl = nil, 0
	}
	if n == 0 {
		return
	}
	obs := c.s
	if !enough {
		if len(c.pend) == 0 {
			c.pendSince = now
		}
		c.pend = append(c.pend, c.s...)
		c.s = c.s[:0]
		c.pendEl++
		if len(c.pend) < 10 {
			return
		}
		obs, el = c.pend, c.pendEl
		c.pendEl = 0
	}
	x := math.Max(1e-6, med(obs))
	c.s = c.s[:0]
	if !enough {
		c.pend = nil
	}
	c.baseline(x, el)
	g := math.Min(1, math.Max(.5, c.base*1.25/x))
	if pool {
		peak, c.poolPeak = c.poolPeak, 0
	} else if !enough {
		return
	}
	if float64(peak) < c.est/2 {
		return
	}
	t := c.est*g + math.Min(4, c.est*.25)
	c.est = math.Min(c.max, math.Max(c.min, c.est+.2*(t-c.est)))
	c.limit = int(c.est)
}

type ev struct{ t, start float64 }
type pq []ev

func (p pq) Len() int           { return len(p) }
func (p pq) Less(i, j int) bool { return p[i].t < p[j].t }
func (p pq) Swap(i, j int)      { p[i], p[j] = p[j], p[i] }
func (p *pq) Push(x any)        { *p = append(*p, x.(ev)) }
func (p *pq) Pop() any          { o := *p; x := o[len(o)-1]; *p = o[:len(o)-1]; return x }

type res struct {
	ref, tot []int // per second
	lim      []int
}

func run(tr []float64, seed int64, workers, initial int, load, dur float64, slow func(float64) float64) res {
	r := rand.New(rand.NewSource(seed))
	mean := 0.0
	for _, v := range tr {
		mean += v / float64(len(tr))
	}
	c := newCtl(initial)
	var run pq
	var q []float64
	n := int(dur)
	o := res{make([]int, n+1), make([]int, n+1), make([]int, n+1)}
	start := func(now, arr float64) {
		heap.Push(&run, ev{now + tr[r.Intn(len(tr))]/mean*MEAN*slow(now), arr})
	}
	next, tick := 0.0, 1.0
	for {
		t := math.Min(next, tick)
		if len(run) > 0 && run[0].t <= t {
			e := heap.Pop(&run).(ev)
			c.inflight--
			c.s = append(c.s, e.t-e.start)
			if len(q) > 0 {
				a := q[0]
				q = q[1:]
				start(e.t, a)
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
		if c.inflight >= c.limit {
			o.ref[int(t)]++
		} else {
			c.inflight++
			c.peak = max(c.peak, c.inflight)
			if len(run) < workers {
				start(t, t)
			} else {
				q = append(q, t)
			}
		}
		next += r.ExpFloat64() * MEAN / (load * float64(workers))
	}
}

func pct(o res, a, b int) float64 {
	x, y := 0, 0
	for i := a; i < b; i++ {
		x += o.ref[i]
		y += o.tot[i]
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

func mainOld() {
	b, _ := os.ReadFile("../envoy-remedy/trace.json")
	T := map[string][]float64{}
	if err := json.Unmarshal(b, &T); err != nil {
		panic(err)
	}
	var ks []string
	for k := range T {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	one := func(float64) float64 { return 1 }
	slow := func(t float64) float64 {
		if t >= 400 && t < 460 {
			return 4
		}
		return 1
	}
	type tc struct {
		name         string
		w, init, dur int
		f            func(res) []float64
		sl           func(float64) float64
	}
	lim := func(o res, w int) float64 {
		for i, v := range o.lim {
			if v >= w {
				return float64(i)
			}
		}
		return math.NaN()
	}
	for _, c := range []tc{
		{"cold start 64 workers, initial 3 (default): refused% first 60 s | s until <1% | s until limit>=64 | refused% after 180 s", 64, 3, 600,
			func(o res) []float64 {
				return []float64{pct(o, 0, 60), settle(o, 0, 600), lim(o, 64), pct(o, 180, 600)}
			}, one},
		{"cold start 64 workers, initial 64: refused% first 60 s | s until <1% | refused% after 180 s", 64, 64, 600,
			func(o res) []float64 { return []float64{pct(o, 0, 60), settle(o, 0, 600), pct(o, 180, 600)} }, one},
		{"cold start 256 workers, initial 3: refused% first 60 s | s until <1%", 256, 3, 900,
			func(o res) []float64 { return []float64{pct(o, 0, 60), settle(o, 0, 900)} }, one},
		{"cold start 1024 workers, initial 3: refused% first 60 s | s until <1%", 1024, 3, 1800,
			func(o res) []float64 { return []float64{pct(o, 0, 60), settle(o, 0, 1800)} }, one},
		{"60 s slowdown x4, 64 workers, initial 64: refused% during | refused% first 60 s after | s after end until <1%", 64, 64, 900,
			func(o res) []float64 { return []float64{pct(o, 400, 460), pct(o, 470, 530), settle(o, 460, 900)} }, slow},
	} {
		var mu sync.Mutex
		var wg sync.WaitGroup
		per := make([][]float64, 0)
		sem := make(chan int, 8)
		for _, k := range ks {
			wg.Add(1)
			go func() {
				defer wg.Done()
				sem <- 1
				defer func() { <-sem }()
				var S []float64
				for s := int64(1); s <= 5; s++ {
					v := c.f(run(T[k], s, c.w, c.init, .7, float64(c.dur), c.sl))
					if S == nil {
						S = make([]float64, len(v))
					}
					for i := range v {
						S[i] += v[i] / 5
					}
				}
				mu.Lock()
				per = append(per, S)
				mu.Unlock()
			}()
		}
		wg.Wait()
		fmt.Println(c.name)
		for i := range per[0] {
			var a []float64
			for _, p := range per {
				a = append(a, p[i])
			}
			sort.Float64s(a)
			fmt.Printf("   median %.2f  range %.2f-%.2f (19 services, mean of 5 seeds each)\n", a[9], a[0], a[18])
		}
	}
}

func main() {
	if len(os.Args) < 2 {
		mainOld()
	} else if os.Args[1] == "slow" {
		mainSlow()
	} else if os.Args[1] == "pool" {
		mainPool()
	} else {
		mainInit()
	}
}

func mainInit() {
	b, _ := os.ReadFile("../envoy-remedy/trace.json")
	T := map[string][]float64{}
	if err := json.Unmarshal(b, &T); err != nil {
		panic(err)
	}
	for _, x := range []struct{ m, k float64 }{{1, 1}, {2, 1}, {.08, 4}, {.5, 4}, {1, 4}} {
		MEAN = x.m
		var mu sync.Mutex
		var wg sync.WaitGroup
		stuck, over := 0, 0
		for _, tr := range T {
			for s := int64(1); s <= 3; s++ {
				wg.Add(1)
				go func() {
					defer wg.Done()
					o := run(tr, s, 64, 64, .7, 1800, func(t float64) float64 {
						if t >= 300 && t < 600 {
							return x.k
						}
						return 1
					})
					mu.Lock()
					defer mu.Unlock()
					if o.lim[1799] == 3 {
						stuck++
					}
					if pct(o, 1200, 1800) > 50 {
						over++
					}
				}()
			}
		}
		wg.Wait()
		fmt.Printf("initial 64, mean %4.0f ms, slowdown x%.0f from 300 to 600 s: limit 3 at the end %2d of 57, over half refused in the last 10 min %2d\n", x.m*1000, x.k, stuck, over)
	}
}
func mainSlow() {
	b, _ := os.ReadFile("../envoy-remedy/trace.json")
	T := map[string][]float64{}
	if err := json.Unmarshal(b, &T); err != nil {
		panic(err)
	}
	T["constant"] = []float64{1}
	var ks []string
	for k := range T {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	one := func(float64) float64 { return 1 }
	fmt.Println("defaults, 64 workers, 70% load, 30 min, 3 seeds. Limit at the end; refused% in the last 10 min")
	for _, m := range []float64{.2, .25, .3, .35, .4, .5, 1, 2} {
		MEAN = m
		stuck, reached, tot := 0, 0, 0
		var ref []float64
		cs := ""
		var mu sync.Mutex
		var wg sync.WaitGroup
		for _, k := range ks {
			for s := int64(1); s <= 3; s++ {
				wg.Add(1)
				go func() {
					defer wg.Done()
					o := run(T[k], s, 64, 3, .7, 1800, one)
					l, f := o.lim[1799], pct(o, 1200, 1800)
					mu.Lock()
					defer mu.Unlock()
					if k == "constant" {
						cs += fmt.Sprintf(" %d", l)
						return
					}
					tot++
					if l == 3 {
						stuck++
					}
					if l >= 45 {
						reached++
					}
					ref = append(ref, f)
				}()
			}
		}
		wg.Wait()
		sort.Float64s(ref)
		fmt.Printf("mean %4.0f ms: limit still 3 in %2d of %d runs, >=45 in %2d | refused%% median %.1f range %.1f-%.1f | constant times, final limit:%s\n", m*1000, stuck, tot, reached, ref[len(ref)/2], ref[0], ref[len(ref)-1], cs)
	}
}

func mainPool() {
	b, _ := os.ReadFile("../envoy-remedy/trace.json")
	T := map[string][]float64{}
	if err := json.Unmarshal(b, &T); err != nil {
		panic(err)
	}
	one := func(float64) float64 { return 1 }
	for _, x := range []struct{ m, load float64 }{{.08, .7}, {.5, .7}, {1, .7}, {2, .7}, {1, 1.5}} {
		for _, p := range []bool{false, true} {
			MEAN, pool = x.m, p
			stuck := 0
			var ref, lim []float64
			for _, tr := range T {
				for s := int64(1); s <= 3; s++ {
					o := run(tr, s, 64, 3, x.load, 1800, one)
					if o.lim[1799] == 3 {
						stuck++
					}
					ref, lim = append(ref, pct(o, 1200, 1800)), append(lim, float64(o.lim[1799]))
				}
			}
			sort.Float64s(ref)
			sort.Float64s(lim)
			c := run([]float64{1}, 1, 64, 3, x.load, 1800, one)
			fmt.Printf("mean %4.0f ms load %.1f pooled=%-5v stuck %2d of 57 | refused%% last 10 min median %.2f range %.2f-%.2f | limit median %.0f range %.0f-%.0f | constant: limit %d\n", x.m*1000, x.load, p, stuck, ref[28], ref[0], ref[56], lim[28], lim[0], lim[56], c.lim[1799])
		}
	}
}
