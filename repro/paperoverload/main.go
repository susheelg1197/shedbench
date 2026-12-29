// A real overload for the closed loop of papersim: does Gradient2 still protect the server when it is
// fed the window mean? See PREDICTIONS.md.
//
// go run ./repro/paperoverload
package main

import (
	"container/heap"
	"flag"
	"fmt"
	"math"
	"math/rand/v2"
	"sort"
	"sync"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
)

type ev struct{ t, start float64 }
type evh []ev

func (h evh) Len() int           { return len(h) }
func (h evh) Less(i, j int) bool { return h[i].t < h[j].t }
func (h evh) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *evh) Push(x any)        { *h = append(*h, x.(ev)) }
func (h *evh) Pop() any          { o := *h; x := o[len(o)-1]; *h = o[:len(o)-1]; return x }

const (
	mean    = 0.08
	workers = 64
	seeds   = 10
)

// The overload lasts from start to stop. Phases, in seconds; the first one is the healthy period before it.
var (
	start, stop, secs = 1800.0, 5400.0, 7200.0
	edges             = []float64{600, start, start + 30, start + 120, start + 600, stop, stop + 120, secs}
	names             = []string{"before", "0-30 s", "30 s-2 min", "2-10 min", "10-60 min", "after 0-2 min", "after 2-30 min"}
)

type phase struct {
	acc, rej, busy, lim, limT float64
	rt                        []float64
}

func at(t float64) int {
	for i := len(edges) - 2; i >= 0; i-- {
		if t >= edges[i] {
			return i
		}
	}
	return -1
}

type cell struct{ rej, work, p50, p99, lim float64 }

// sim: mode 0 no limiter, 1 fed the minimum, 2 fed the mean. halve: the overload is a loss of half the workers.
func sim(sigma float64, mode, limCap int, tol float64, halve bool, seed uint64) []cell {
	r := rand.New(rand.NewPCG(seed, 4))
	g, _ := limit.NewGradient2LimitWithRTTTolerance("g", 20, limCap, 20, func(int) int { return 4 }, 0.2, 600, tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	draw := func() float64 { return mean * math.Exp(sigma*r.NormFloat64()-sigma*sigma/2) }
	ph := make([]phase, len(names))
	h := &evh{}
	var queue []float64
	head := 0
	busy, inflight, maxIn := 0, 0, 0
	lo, sum, cnt := math.Inf(1), 0.0, 0
	next, t, last := 1.0, 0.0, 0.0
	over := func(t float64) bool { return t >= start && t < stop }
	cur := func(t float64) int {
		if halve && over(t) {
			return workers / 2
		}
		return workers
	}
	advance := func(to float64) {
		if p := at(last); p >= 0 {
			ph[p].busy += float64(min(busy, cur(last))) / float64(cur(last)) * (to - last)
			ph[p].lim += float64(g.EstimatedLimit()) * (to - last)
			ph[p].limT += to - last
		}
		last = to
	}
	fill := func(t float64) {
		for busy < cur(t) && head < len(queue) {
			s := queue[head]
			head++
			busy++
			heap.Push(h, ev{t + draw(), s})
		}
	}
	complete := func(e ev) {
		advance(e.t)
		busy--
		inflight--
		rtt := e.t - e.start
		if p := at(e.start); p >= 0 {
			ph[p].rt = append(ph[p].rt, rtt)
		}
		lo, sum, cnt = math.Min(lo, rtt), sum+rtt, cnt+1
		if e.t > next && cnt >= 100 {
			x := lo
			if mode == 2 {
				x = sum / float64(cnt)
			}
			if mode > 0 {
				g.OnSample(0, int64(x*1e9), maxIn, false)
			}
			lo, sum, cnt, maxIn = math.Inf(1), 0, 0, inflight
			next = e.t + 1
		}
		fill(e.t)
	}
	for t < secs {
		load := 0.7
		if over(t) && !halve {
			load = 1.5
		}
		t += r.ExpFloat64() / (load * workers / mean)
		for h.Len() > 0 && (*h)[0].t <= t {
			complete(heap.Pop(h).(ev))
		}
		if t > secs {
			break
		}
		advance(t)
		p := at(t)
		if mode > 0 && inflight >= g.EstimatedLimit() {
			if p >= 0 {
				ph[p].rej++
			}
			continue
		}
		if p >= 0 {
			ph[p].acc++
		}
		inflight++
		maxIn = max(maxIn, inflight)
		queue = append(queue, t)
		fill(t)
	}
	out := make([]cell, len(ph))
	for i, p := range ph {
		sort.Float64s(p.rt)
		q := func(f float64) float64 { return 1000 * p.rt[int(f*float64(len(p.rt)-1))] }
		out[i] = cell{100 * p.rej / (p.acc + p.rej), 100 * p.busy / p.limT, q(.5), q(.99), p.lim / p.limT}
	}
	return out
}

func main() {
	short := flag.Bool("short", false, "the schedule of ../paperoverload-server: 5 min at 70%, 20 min of overload, 5 min at 70%")
	drift := flag.Float64("drift", 0, "hours: print only the mean-fed limiter at tolerance 1, cap 1000, in ten-minute slices of an overload this long")
	flag.Parse()
	if *short {
		start, stop, secs = 300, 1500, 1800
		edges = []float64{120, start, start + 30, start + 120, start + 600, stop, stop + 120, secs}
		names = []string{"before", "0-30 s", "30 s-2 min", "2-10 min", "10-20 min", "after 0-2 min", "after 2-5 min"}
	}
	if *drift > 0 {
		stop = start + 3600**drift
		secs = stop + 1800
		edges, names = []float64{600}, []string{"before"}
		for t := start; t < stop; t += 600 {
			edges, names = append(edges, t), append(names, fmt.Sprintf("%.0f-%.0f min", (t-start)/60, (t-start)/60+10))
		}
		edges, names = append(edges, stop, secs), append(names, "after")
		for _, halve := range []bool{false, true} {
			for _, sigma := range []float64{0.25, 0.5, 1} {
				un := 1000 * mean * math.Exp(-sigma*sigma/2)
				fmt.Printf("== %s, sigma %.2f, unloaded median %.0f ms, mean of %d seeds\n", map[bool]string{false: "arrivals at 150%", true: "half the workers lost"}[halve], sigma, un, seeds)
				var res [seeds][]cell
				var wg sync.WaitGroup
				for s := range res {
					wg.Add(1)
					go func() { defer wg.Done(); res[s] = sim(sigma, 2, 1000, 1, halve, uint64(s)) }()
				}
				wg.Wait()
				for i, n := range names {
					var m cell
					for _, x := range res {
						m.rej, m.work, m.p50, m.lim = m.rej+x[i].rej/seeds, m.work+x[i].work/seeds, m.p50+x[i].p50/seeds, m.lim+x[i].lim/seeds
					}
					fmt.Printf("  %-12s rejected %5.1f%%  work %5.1f%%  median %5.0f ms, %.2f times unloaded  limit %4.0f\n", n, m.rej, m.work, m.p50, m.p50/un, m.lim)
				}
			}
		}
		return
	}
	for _, halve := range []bool{false, true} {
		fmt.Printf("== overload by %s, %.0f min; mean of %d seeds (range of rejected)\n", map[bool]string{false: "arrivals at 150%", true: "losing half the workers"}[halve], (stop-start)/60, seeds)
		for _, sigma := range []float64{0.25, 0.5, 1} {
			fmt.Printf("lognormal sigma %.2f, unloaded median %.0f ms\n", sigma, 1000*mean*math.Exp(-sigma*sigma/2))
			for _, c := range []struct {
				mode, limCap int
				tol          float64
			}{{1, 200, 1}, {2, 200, 1}, {1, 200, 1.5}, {2, 200, 1.5}, {1, 1000, 1}, {2, 1000, 1}, {1, 1000, 1.5}, {2, 1000, 1.5}} {
				var res [seeds][]cell
				var wg sync.WaitGroup
				for s := range res {
					wg.Add(1)
					go func() { defer wg.Done(); res[s] = sim(sigma, c.mode, c.limCap, c.tol, halve, uint64(s)) }()
				}
				wg.Wait()
				fmt.Printf("  fed the %s, tolerance %.1f, cap %d\n", []string{"", "minimum", "mean"}[c.mode], c.tol, c.limCap)
				for i, n := range names {
					var m cell
					a, b := math.Inf(1), 0.0
					for _, x := range res {
						y := x[i]
						m.rej, m.work, m.p50, m.p99, m.lim = m.rej+y.rej/seeds, m.work+y.work/seeds, m.p50+y.p50/seeds, m.p99+y.p99/seeds, m.lim+y.lim/seeds
						a, b = math.Min(a, y.rej), math.Max(b, y.rej)
					}
					fmt.Printf("    %-15s rejected %5.1f%% (%.1f-%.1f)  work %5.1f%%  median %5.0f ms  p99 %5.0f ms  limit %4.0f\n", n, m.rej, a, b, m.work, m.p50, m.p99, m.lim)
				}
			}
		}
	}
}
