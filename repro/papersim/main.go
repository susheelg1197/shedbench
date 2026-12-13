// Second experiment program for the paper.
//
//	F. Ablation: a re-implementation of the Gradient2 update, checked against the library,
//	   run with and without the baseline correction (L *= 0.9 when L/S > 2).
//	G. Closed-loop discrete-event simulation in virtual time: Poisson arrivals, 64 workers with a
//	   FIFO queue, the library's Gradient2Limit, and a window layer that follows DefaultLimiter's
//	   rule (update on the first completion more than 1 s after the last update, if the window
//	   holds at least 100 samples; report the window minimum or mean and the maximum in-flight).
//
// go run ./repro/papersim
package main

import (
	"container/heap"
	"fmt"
	"math"
	"math/rand/v2"
	"sync"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
)

type dist struct {
	name string
	f    func(r *rand.Rand) float64 // mean 1
}

var dists = []dist{
	{"lognormal s=0.25", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64()*0.25 - 0.03125) }},
	{"lognormal s=0.5", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64()*0.5 - 0.125) }},
	{"lognormal s=1.0", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64() - 0.5) }},
	{"exponential", func(r *rand.Rand) float64 { return r.ExpFloat64() }},
	{"floor + exponential", func(r *rand.Rand) float64 { return 0.0625 + 0.9375*r.ExpFloat64() }},
}

// own is a re-implementation of Gradient2Limit.OnSample with in-flight equal to the limit.
type own struct {
	E, L, sum   float64
	n           int
	lo, hi, tol float64
	correction  bool
	corrections int
}

func (o *own) sample(x float64) {
	if o.n < 10 {
		o.n++
		o.sum += x
		o.L = o.sum / float64(o.n)
	} else {
		f := 2.0 / 601
		o.L = o.L*(1-f) + x*f
	}
	l := o.L
	if l/x > 2 && o.correction {
		o.L *= 0.9
		o.corrections++
	}
	g := math.Max(0.5, math.Min(1, o.tol*l/x))
	e := o.E*g + 4
	e = o.E*0.8 + e*0.2
	o.E = math.Max(o.lo, math.Min(o.hi, e))
}

func ablation() {
	const windows, n = 20000, 300
	fmt.Println("F. Ablation of the baseline correction (fed the minimum, n=300, tolerance 1, floor 1, cap 10000, 20000 windows)")
	fmt.Printf("%-20s %9s %9s %9s %11s %12s %10s\n", "latency", "library", "own+corr", "own-corr", "fixed point", "L/mean(min)", "corr rate")
	for _, d := range dists {
		r := rand.New(rand.NewPCG(7, 9))
		lib, _ := limit.NewGradient2LimitWithRTTTolerance("g", 20, 10000, 1, func(int) int { return 4 }, 0.2, 600, 1,
			limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
		a := &own{E: 20, lo: 1, hi: 10000, tol: 1, correction: true}
		b := &own{E: 20, lo: 1, hi: 10000, tol: 1}
		var tl, ta, tb, tL, m float64
		xs := make([]float64, windows)
		for w := 0; w < windows; w++ {
			x := math.Inf(1)
			for i := 0; i < n; i++ {
				x = math.Min(x, 80e6*d.f(r))
			}
			x = float64(int64(x) + 1)
			xs[w] = x
			m += x
			lib.OnSample(0, int64(x), lib.EstimatedLimit(), false)
			a.sample(x)
			b.sample(x)
			if w >= windows/2 {
				tl += float64(lib.EstimatedLimit())
				ta += a.E
				tb += b.E
				tL += a.L
			}
		}
		m /= windows
		loss := 0.0
		for _, x := range xs {
			loss += 1 - math.Max(0.5, math.Min(1, m/x))
		}
		h := float64(windows / 2)
		fmt.Printf("%-20s %9.1f %9.1f %9.1f %11.1f %12.2f %9.1f%%\n", d.name, tl/h, ta/h, tb/h, 4/(loss/windows), tL/h/m,
			100*float64(a.corrections)/windows)
	}
}

type ev struct {
	t     float64
	start float64
}
type evh []ev

func (h evh) Len() int           { return len(h) }
func (h evh) Less(i, j int) bool { return h[i].t < h[j].t }
func (h evh) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *evh) Push(x any)        { *h = append(*h, x.(ev)) }
func (h *evh) Pop() any          { o := *h; x := o[len(o)-1]; *h = o[:len(o)-1]; return x }

type result struct{ rej, limit, p99 float64 }

// sim runs the closed loop for secs simulated seconds and reports on the part after warm.
func sim(d dist, useMean bool, load, tol float64, seed uint64, secs, warm float64) result {
	const workers, mean = 64, 0.08
	rps := load * workers / mean
	r := rand.New(rand.NewPCG(seed, 4))
	g, _ := limit.NewGradient2LimitWithRTTTolerance("g", 20, 200, 20, func(int) int { return 4 }, 0.2, 600, tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	h := &evh{}
	var queue []float64 // admission times of requests waiting for a worker
	busy, inflight, maxIn := 0, 0, 0
	lo, sum, cnt := math.Inf(1), 0.0, 0
	next := 1.0
	var acc, rej int
	var limSum, limT, lastT float64
	t := 0.0
	complete := func(e ev) {
		busy--
		inflight--
		rtt := e.t - e.start
		lo, sum, cnt = math.Min(lo, rtt), sum+rtt, cnt+1
		if e.t > next && cnt >= 100 {
			x := lo
			if useMean {
				x = sum / float64(cnt)
			}
			g.OnSample(0, int64(x*1e9), maxIn, false)
			lo, sum, cnt, maxIn = math.Inf(1), 0, 0, inflight
			next = e.t + 1
		}
		if len(queue) > 0 {
			s := queue[0]
			queue = queue[1:]
			busy++
			heap.Push(h, ev{e.t + mean*d.f(r), s})
		}
	}
	for {
		t += r.ExpFloat64() / rps
		for h.Len() > 0 && (*h)[0].t <= t {
			complete(heap.Pop(h).(ev))
		}
		if t > secs {
			break
		}
		if t > warm {
			limSum += float64(g.EstimatedLimit()) * (t - math.Max(lastT, warm))
			limT += t - math.Max(lastT, warm)
		}
		lastT = t
		if inflight >= g.EstimatedLimit() {
			if t > warm {
				rej++
			}
			continue
		}
		if t > warm {
			acc++
		}
		inflight++
		maxIn = max(maxIn, inflight)
		if busy < workers {
			busy++
			heap.Push(h, ev{t + mean*d.f(r), t})
		} else {
			queue = append(queue, t)
		}
	}
	return result{100 * float64(rej) / float64(acc+rej), limSum / limT, 0}
}

func closedLoop() {
	const seeds = 10
	fmt.Println("\nG. Closed loop, virtual time: 64 workers, mean service 80 ms, Poisson arrivals, 4 h, first 30 min discarded, 10 seeds")
	fmt.Println("   cells: rejected % (min-max over seeds) / mean limit")
	fmt.Printf("%-18s %5s %4s %30s %30s\n", "latency", "load", "tol", "fed the minimum", "fed the mean")
	for _, d := range dists[:3] {
		for _, c := range []struct{ load, tol float64 }{{0.5, 1}, {0.7, 1}, {0.9, 1}, {0.7, 1.5}} {
			fmt.Printf("%-18s %4.0f%% %4.1f", d.name, c.load*100, c.tol)
			for _, useMean := range []bool{false, true} {
				var rs, ls float64
				rmin, rmax := math.Inf(1), 0.0
				var out [seeds]result
				var wg sync.WaitGroup
				for s := uint64(0); s < seeds; s++ {
					wg.Add(1)
					go func() {
						defer wg.Done()
						out[s] = sim(d, useMean, c.load, c.tol, s, 14400, 1800)
					}()
				}
				wg.Wait()
				for _, x := range out {
					rs, ls = rs+x.rej, ls+x.limit
					rmin, rmax = math.Min(rmin, x.rej), math.Max(rmax, x.rej)
				}
				fmt.Printf("   %5.1f%% (%4.1f-%4.1f) / %5.0f", rs/seeds, rmin, rmax, ls/seeds)
			}
			fmt.Println()
		}
	}
	fmt.Println("\nH. First 30 s only (cold start from limit 20), lognormal s=0.5, 70% load, tolerance 1, 10 seeds: rejected %")
	for _, useMean := range []bool{false, true} {
		var rs float64
		for s := uint64(0); s < seeds; s++ {
			rs += sim(dists[1], useMean, 0.7, 1, s, 30, 0).rej
		}
		fmt.Printf("   mean-fed=%-5v %5.1f%%\n", useMean, rs/seeds)
	}
	fmt.Println("\nH2. 20-minute runs, nothing discarded, lognormal s=0.5, 70% load, tolerance 1, fed the minimum, 10 seeds: rejected %")
	var rs float64
	rmin, rmax := math.Inf(1), 0.0
	for s := uint64(0); s < seeds; s++ {
		x := sim(dists[1], false, 0.7, 1, s, 1200, 0).rej
		rs, rmin, rmax = rs+x, math.Min(rmin, x), math.Max(rmax, x)
	}
	fmt.Printf("   %5.1f%% (%4.1f-%4.1f)\n", rs/seeds, rmin, rmax)
}

func main() {
	ablation()
	closedLoop()
}
