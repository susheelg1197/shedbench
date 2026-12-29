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
	mean  = 0.08
	seeds = 10
)

// The library's settings and the server; -rate changes them one at a time.
var (
	workers, allowance, longWindow = 64, 4, 600
	smoothing, overLoad            = 0.2, 1.5
	keepTimes                      = true     // response times, for the percentiles
	ramp                           = 0.0      // seconds over which -shift builds up
	baseLoad, slower               = 0.7, 1.0 // -shift: service times are longer by this factor in place of the overload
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
	g, _ := limit.NewGradient2LimitWithRTTTolerance("g", 20, limCap, 20, func(int) int { return allowance }, smoothing, longWindow, tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	over := func(t float64) bool { return t >= start && t < stop }
	draw := func(t float64) float64 {
		m := mean
		if over(t) {
			m *= 1 + (slower-1)*math.Min(1, (t-start+1e-9)/math.Max(ramp, 1e-9))
		}
		return m * math.Exp(sigma*r.NormFloat64()-sigma*sigma/2)
	}
	ph := make([]phase, len(names))
	h := &evh{}
	var queue []float64
	head := 0
	busy, inflight, maxIn := 0, 0, 0
	lo, sum, cnt := math.Inf(1), 0.0, 0
	next, t, last := 1.0, 0.0, 0.0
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
			if head == 1<<16 { // drop what has been served
				queue, head = append([]float64(nil), queue[head:]...), 0
			}
			busy++
			heap.Push(h, ev{t + draw(t), s})
		}
	}
	complete := func(e ev) {
		advance(e.t)
		busy--
		inflight--
		rtt := e.t - e.start
		if p := at(e.start); p >= 0 && keepTimes {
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
		load := baseLoad
		if over(t) && !halve && slower == 1 {
			load = overLoad
		}
		t += r.ExpFloat64() / (load * float64(workers) / mean)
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
		q := func(f float64) float64 {
			if len(p.rt) == 0 {
				return math.NaN()
			}
			return 1000 * p.rt[int(f*float64(len(p.rt)-1))]
		}
		out[i] = cell{100 * p.rej / (p.acc + p.rej), 100 * p.busy / p.limT, q(.5), q(.99), p.lim / p.limT}
	}
	return out
}

func main() {
	short := flag.Bool("short", false, "the schedule of ../paperoverload-server: 5 min at 70%, 20 min of overload, 5 min at 70%")
	tol := flag.Float64("tol", 1, "with -drift: tolerance")
	most := flag.Int("cap", 1000, "with -drift: largest limit")
	fed := flag.String("fed", "mean", "with -drift: mean or min")
	drift := flag.Float64("drift", 0, "hours: print only one limiter, by default fed the mean at tolerance 1 with a cap of 1000, in ten-minute slices of an overload this long")
	rate := flag.Bool("rate", false, "how fast the limit climbs, against the formula in DRIFT-PREDICTIONS.md")
	level := flag.Bool("level", false, "where the limit settles when response times vary, against DRIFT-NOISE-PREDICTIONS.md")
	shift := flag.Bool("shift", false, "requests become 1.4 times longer for an hour without any overload, see SHIFT-PREDICTIONS.md")
	flag.Float64Var(&ramp, "ramp", 0, "with -shift: seconds over which the requests become longer")
	flag.Parse()
	if *shift {
		shifts()
		return
	}
	if *level {
		levels()
		return
	}
	if *rate {
		rates()
		return
	}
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
					go func() {
						defer wg.Done()
						res[s] = sim(sigma, map[string]int{"min": 1, "mean": 2}[*fed], *most, *tol, halve, uint64(s))
					}()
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

// rates measures the climb of the mean-fed limit over hours 1 to 3 of an overload at tolerance 1, and the time from a
// limit of 300 to 900 above it, at sigma 0.25 and cap 5000. T is the lag of the long average, in windows of one second.
func rates() {
	type set struct {
		name                     string
		workers, allowance, long int
		smooth, load, tol        float64
	}
	for _, c := range []set{
		{"defaults", 64, 4, 600, 0.2, 1.5, 1}, {"allowance 8", 64, 8, 600, 0.2, 1.5, 1}, {"long window 1200", 64, 4, 1200, 0.2, 1.5, 1},
		{"long window 300", 64, 4, 300, 0.2, 1.5, 1}, {"smoothing 0.1", 64, 4, 600, 0.1, 1.5, 1}, {"128 workers", 128, 4, 600, 0.2, 1.5, 1},
		{"load 200%", 64, 4, 600, 0.2, 2, 1}, {"tolerance 1.2", 64, 4, 600, 0.2, 1.5, 1.2}, {"tolerance 1.5", 64, 4, 600, 0.2, 1.5, 1.5},
		{"tol 1.1", 64, 4, 600, 0.2, 1.5, 1.1}, {"tol 2.0", 64, 4, 600, 0.2, 1.5, 2}, {"tol 1.5, long 1200", 64, 4, 1200, 0.2, 1.5, 1.5},
		{"tol 1.5, long 300", 64, 4, 300, 0.2, 1.5, 1.5}, {"tol 1.3", 64, 4, 600, 0.2, 1.5, 1.3}, {"tol 1.5, smooth 0.1", 64, 4, 600, 0.1, 1.5, 1.5}, {"tol 1.5, 128 workers", 128, 4, 600, 0.2, 1.5, 1.5},
		{"tol 1.5, allow 8", 64, 8, 600, 0.2, 1.5, 1.5}, {"tol 1.5, allow 2", 64, 2, 600, 0.2, 1.5, 1.5}, {"tol 1.3, smooth 0.1", 64, 4, 600, 0.1, 1.5, 1.3},
		{"tol 2, 1200, allow 6", 64, 6, 1200, 0.2, 1.5, 2},
	} {
		workers, allowance, longWindow, smoothing, overLoad = c.workers, c.allowance, c.long, c.smooth, c.load
		start, stop, secs = 1800, 1800+3*3600, 1800+3*3600+60
		edges, names = []float64{600}, []string{"before"}
		for t := start; t < stop; t += 60 {
			edges, names = append(edges, t), append(names, "")
		}
		edges, names = append(edges, stop, secs), append(names, "after")
		var res [seeds][]cell
		var wg sync.WaitGroup
		for s := range res {
			wg.Add(1)
			go func() { defer wg.Done(); res[s] = sim(0.25, 2, 5000, c.tol, false, uint64(s)) }()
		}
		wg.Wait()
		T, q, s := float64(c.long-1)/2, float64(c.allowance), c.smooth
		lo, hi, sum := math.Inf(1), 0.0, 0.0
		for _, x := range res {
			var v float64
			if c.tol == 1 { // places per hour, from the minute after hour 1 to the last minute of hour 3
				v = (x[180].lim - x[61].lim) / 119 * 60
			} else { // minutes from 300 to 900, interpolated between the averages of whole minutes
				reach := func(l float64) float64 {
					for i := 2; i <= 180; i++ {
						if x[i].lim >= l {
							return float64(i) - (x[i].lim-l)/(x[i].lim-x[i-1].lim)
						}
					}
					return math.NaN()
				}
				v = reach(900) - reach(300)
			}
			lo, hi, sum = math.Min(lo, v), math.Max(hi, v), sum+v
		}
		want, unit := 3600*s*q/(1+s*T), "places an hour"
		if c.tol > 1 {
			k := c.tol - 1
			b := s + 1/T
			grow := (math.Sqrt(b*b+4*s*k/T) - b) / 2
			top := math.Min(math.Max(s*q/grow-q/k, 300), 900) // from here the gradient is 1 and the limit gains s q per update
			want, unit = (math.Log((top+q/k)/(300+q/k))/grow+(900-top)/(s*q))/60, "minutes from 300 to 900"
		}
		fmt.Printf("%-20s formula %6.1f   simulated %6.1f (%.1f-%.1f)   %s, off by %+.0f%%\n", c.name, want, sum/seeds, lo, hi, unit, 100*(sum/seeds/want-1))
	}
}

// levels runs a 48-hour overload at tolerance 1 and prints the mean limit over 6-hour slices of the second day, next to
// the level at which the noise of the window mean cancels the queue allowance.
func levels() {
	overLoad, keepTimes = 1.5, false
	start, stop, secs = 1800, 1800+48*3600, 1800+48*3600+60
	for _, c := range []struct {
		name                     string
		sigma                    float64
		workers, allowance, long int
		smooth                   float64
	}{
		{"sigma 1.0", 1, 64, 4, 600, 0.2}, {"sigma 1.0, allowance 8", 1, 64, 8, 600, 0.2}, {"sigma 1.0, 128 workers", 1, 128, 4, 600, 0.2},
		{"sigma 1.0, long window 1200", 1, 64, 4, 1200, 0.2}, {"sigma 1.0, smoothing 0.1", 1, 64, 4, 600, 0.1}, {"sigma 0.5", 0.5, 64, 4, 600, 0.2},
	} {
		workers, allowance, longWindow, smoothing = c.workers, c.allowance, c.long, c.smooth
		edges, names = []float64{600, start}, []string{"before"}
		for _, h := range []int{6, 12, 24, 30, 36, 42, 48} {
			edges, names = append(edges, start+float64(h)*3600), append(names, "")
		}
		edges, names = append(edges, secs), append(names, "after")
		var res [seeds][]cell
		var wg sync.WaitGroup
		for s := range res {
			wg.Add(1)
			go func() { defer wg.Done(); res[s] = sim(c.sigma, 2, 5000, 1, false, uint64(s)) }()
		}
		wg.Wait()
		cv := math.Sqrt(math.Exp(c.sigma*c.sigma) - 1)
		want := float64(c.allowance) * math.Sqrt(2*math.Pi) * math.Sqrt(float64(c.workers)/mean) / cv
		fmt.Printf("%-28s formula %4.0f   hours", c.name, want)
		for i, h := range []string{"0-6", "6-12", "12-24", "24-30", "30-36", "36-42", "42-48"} {
			sum := 0.0
			for _, x := range res {
				sum += x[i+1].lim / seeds
			}
			fmt.Printf("  %s: %.0f", h, sum)
		}
		sum := 0.0
		for _, x := range res {
			sum += (x[6].lim + x[7].lim) / 2 / seeds
		}
		fmt.Printf("   last 12 h %.0f, off by %+.0f%%\n", sum, 100*(sum/want-1))
	}
}

// shifts: load 50%, then service times 1.4 times as long for an hour (load 70%), then as before.
func shifts() {
	baseLoad, slower = 0.5, 1.4
	edges = []float64{600, start, start + 600, start + 1200, stop, stop + 600, secs}
	names = []string{"before", "0-10 min", "10-20 min", "20-60 min", "back 0-10", "back 10-30"}
	for _, sigma := range []float64{0.25, 0.5, 1} {
		for _, tol := range []float64{1, 1.5, 2} {
			for mode, fed := range map[int]string{1: "min", 2: "mean"} {
				var res [seeds][]cell
				var wg sync.WaitGroup
				for s := range res {
					wg.Add(1)
					go func() { defer wg.Done(); res[s] = sim(sigma, mode, 200, tol, false, uint64(s)) }()
				}
				wg.Wait()
				fmt.Printf("sigma %.2f tolerance %.1f fed %-4s rejected%% (limit):", sigma, tol, fed)
				for i, n := range names {
					rej, lim := 0.0, 0.0
					for _, x := range res {
						rej, lim = rej+x[i].rej/seeds, lim+x[i].lim/seeds
					}
					fmt.Printf("  %s %.1f (%.0f)", n, rej, lim)
				}
				fmt.Println()
			}
		}
	}
}
