// Third experiment program for the paper: real response times.
//
// Input: data/alibaba2022_rt.csv (timestamp_ms,service,interface,rt_ms), made by fetch.sh from the
// public Alibaba 2022 microservice trace (MSCallGraph, first 30 minutes). interfaces.txt is written by
// select.py; the rule is in that file.
//
//	I. Per interface: the window minimum and mean, for windows drawn independently (n=560, the
//	   window size of the simulation at 70% load) and for consecutive calls in trace order.
//	J. The closed-loop simulation of papersim, with service times taken from each interface
//	   (rescaled to a mean of 80 ms): drawn independently, or replayed in trace order.
//
// Two interfaces contain calls that look like timeouts; ../papertrace-notimeout repeats the test without them.
//
// go run ./repro/papertrace
package main

import (
	"bufio"
	"container/heap"
	"fmt"
	"math"
	"math/rand/v2"
	"os"
	"sort"
	"strconv"
	"strings"
	"sync"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
)

type call struct{ ts, rt float64 }

type iface struct {
	name  string
	calls []call // trace order
	mean  float64
}

// draw returns one service time with mean about 1. dither spreads each 1 ms reading over its bin.
func (f *iface) draw(r *rand.Rand, dither bool) float64 {
	x := f.calls[r.IntN(len(f.calls))].rt
	if dither {
		x += r.Float64() - 0.5
	}
	return math.Max(x, 0.05) / f.mean
}

func load(path string) []*iface {
	fh, err := os.Open(path)
	if err != nil {
		fmt.Println("missing", path, "- run repro/papertrace/fetch.sh first")
		os.Exit(1)
	}
	defer fh.Close()
	m := map[string]*iface{}
	sc := bufio.NewScanner(fh)
	for sc.Scan() {
		p := strings.Split(sc.Text(), ",")
		if len(p) != 4 {
			continue
		}
		ts, e1 := strconv.ParseFloat(p[0], 64)
		rt, e2 := strconv.ParseFloat(p[3], 64)
		if e1 != nil || e2 != nil || rt < 0 {
			continue
		}
		k := p[1] + "/" + p[2]
		if m[k] == nil {
			m[k] = &iface{name: k}
		}
		m[k].calls = append(m[k].calls, call{ts, rt})
	}
	var out []*iface
	for _, f := range m {
		sort.SliceStable(f.calls, func(i, j int) bool { return f.calls[i].ts < f.calls[j].ts })
		for _, c := range f.calls {
			f.mean += c.rt
		}
		f.mean /= float64(len(f.calls))
		out = append(out, f)
	}
	sort.Slice(out, func(i, j int) bool { return cv(rts(out[i])) < cv(rts(out[j])) })
	return out
}

func rts(f *iface) []float64 {
	x := make([]float64, len(f.calls))
	for i, c := range f.calls {
		x[i] = c.rt
	}
	return x
}

func cv(x []float64) float64 {
	var s, q float64
	for _, v := range x {
		s += v
	}
	m := s / float64(len(x))
	for _, v := range x {
		q += (v - m) * (v - m)
	}
	return math.Sqrt(q/float64(len(x))) / m
}

func pct(x []float64, p float64) float64 {
	s := append([]float64(nil), x...)
	sort.Float64s(s)
	return s[int(p*float64(len(s)-1))]
}

func windowStats(f *iface) (cvMinOrd, cvMeanOrd, cvMinIID, cvMeanIID float64, blocks int) {
	const n = 560
	r := rand.New(rand.NewPCG(11, 13))
	var mo, ao, mi, ai []float64
	for i := 0; i+n <= len(f.calls); i += n {
		lo, s := math.Inf(1), 0.0
		for _, c := range f.calls[i : i+n] {
			x := c.rt + r.Float64() - 0.5
			lo, s = math.Min(lo, x), s+x
		}
		mo, ao = append(mo, math.Max(lo, 0.05)), append(ao, s/n)
	}
	for w := 0; w < 5000; w++ {
		lo, s := math.Inf(1), 0.0
		for i := 0; i < n; i++ {
			x := f.draw(r, true)
			lo, s = math.Min(lo, x), s+x
		}
		mi, ai = append(mi, lo), append(ai, s/n)
	}
	return cv(mo), cv(ao), cv(mi), cv(ai), len(mo)
}

// medianMin is the median, in ms, of the minimum of 560 independent raw readings.
func medianMin(f *iface) float64 {
	r := rand.New(rand.NewPCG(5, 6))
	var m []float64
	for w := 0; w < 2001; w++ {
		lo := math.Inf(1)
		for i := 0; i < 560; i++ {
			lo = math.Min(lo, f.calls[r.IntN(len(f.calls))].rt)
		}
		m = append(m, lo)
	}
	return pct(m, 0.5)
}

// source returns, for one seed, a function that yields service times with mean about 1.
type source func(seed uint64) func(*rand.Rand) float64

func iid(f *iface, dither bool) source {
	return func(uint64) func(*rand.Rand) float64 { return func(r *rand.Rand) float64 { return f.draw(r, dither) } }
}

// noZero draws independently from the calls with a non-zero reading.
func noZero(f *iface) source {
	var x []float64
	var m float64
	for _, c := range f.calls {
		if c.rt > 0 {
			x = append(x, c.rt)
			m += c.rt
		}
	}
	m /= float64(len(x))
	return func(uint64) func(*rand.Rand) float64 {
		return func(r *rand.Rand) float64 { return math.Max(x[r.IntN(len(x))]+r.Float64()-0.5, 0.05) / m }
	}
}

// subset draws independently from the readings in x, rescaled to mean 1.
func subset(x []float64) source {
	var m float64
	for _, v := range x {
		m += v
	}
	m /= float64(len(x))
	return func(uint64) func(*rand.Rand) float64 {
		return func(r *rand.Rand) float64 { return math.Max(x[r.IntN(len(x))]+r.Float64()-0.5, 0.05) / m }
	}
}

// trimLow drops the readings below the 0.1th percentile: the rare fast responses.
func trimLow(f *iface) source { return subset(trimmed(f)) }

func trimmed(f *iface) []float64 {
	all := rts(f)
	lo := pct(all, 0.001)
	var x []float64
	for _, c := range f.calls {
		if c.rt >= lo {
			x = append(x, c.rt)
		}
	}
	return x
}

// deduped drops calls that repeat the timestamp and reading of an earlier call of the same interface. fetch.sh
// already drops records identical in every field, so what this still finds are distinct calls.
func deduped(f *iface) []float64 {
	seen := map[call]bool{}
	var x []float64
	for _, c := range f.calls {
		if !seen[c] {
			seen[c] = true
			x = append(x, c.rt)
		}
	}
	return x
}

// ordered replays the calls in trace order, cyclically, from a start that depends on the seed.
func ordered(f *iface) source {
	return func(seed uint64) func(*rand.Rand) float64 {
		i := int(seed) * len(f.calls) / 10
		return func(r *rand.Rand) float64 {
			x := f.calls[i%len(f.calls)].rt + r.Float64() - 0.5
			i++
			return math.Max(x, 0.05) / f.mean
		}
	}
}

func zeros(f *iface) (n int) {
	for _, c := range f.calls {
		if c.rt == 0 {
			n++
		}
	}
	return
}

type ev struct{ t, start float64 }
type evh []ev

func (h evh) Len() int           { return len(h) }
func (h evh) Less(i, j int) bool { return h[i].t < h[j].t }
func (h evh) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *evh) Push(x any)        { *h = append(*h, x.(ev)) }
func (h *evh) Pop() any          { o := *h; x := o[len(o)-1]; *h = o[:len(o)-1]; return x }

type result struct{ rej, limit float64 }

// sim is papersim's closed loop with the service time taken from draw.
func sim(draw func(*rand.Rand) float64, useMean bool, load, tol float64, seed uint64, secs, warm float64) result {
	const workers, mean = 64, 0.08
	rps := load * workers / mean
	r := rand.New(rand.NewPCG(seed, 4))
	g, _ := limit.NewGradient2LimitWithRTTTolerance("g", 20, 200, 20, func(int) int { return 4 }, 0.2, 600, tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	h := &evh{}
	var queue []float64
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
			heap.Push(h, ev{e.t + mean*draw(r), s})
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
			heap.Push(h, ev{t + mean*draw(r), t})
		} else {
			queue = append(queue, t)
		}
	}
	return result{100 * float64(rej) / float64(acc+rej), limSum / limT}
}

func run(src source, useMean bool, load, tol float64) (mean, lo, hi, lim float64) {
	const seeds = 10
	var out [seeds]result
	var wg sync.WaitGroup
	for s := uint64(0); s < seeds; s++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			out[s] = sim(src(s), useMean, load, tol, s, 14400, 1800)
		}()
	}
	wg.Wait()
	lo = math.Inf(1)
	for _, x := range out {
		mean, lim = mean+x.rej/seeds, lim+x.limit/seeds
		lo, hi = math.Min(lo, x.rej), math.Max(hi, x.rej)
	}
	return
}

func main() {
	path, title := "repro/papertrace/data/alibaba2022_rt.csv", "Alibaba 2022 trace, 30 minutes"
	if p := os.Getenv("TRACE_CSV"); p != "" { // another trace in the same format, see azure/
		path, title = p, "Trace "+p
	}
	fs := load(path)
	if os.Getenv("SLOWEST") != "" { // what the slowest calls do to the mean-fed limiter, see azure/slowest.txt
		fmt.Println("Mean-fed limiter, 70% load, 10 seeds, rejected % (min-max). Independent draws at tolerance 1 with all calls, then without the")
		fmt.Println("slowest 0.1, 0.5 and 1%; last two: calls in recorded order at tolerance 1 and 1.5")
		for _, f := range fs {
			all := rts(f)
			fmt.Printf("%-26s", f.name)
			for _, p := range []float64{1, 0.999, 0.995, 0.99} {
				var x []float64
				for _, v := range all {
					if v <= pct(all, p) {
						x = append(x, v)
					}
				}
				m, lo, hi, _ := run(subset(x), true, 0.7, 1)
				fmt.Printf(" %5.1f (%4.1f-%4.1f)", m, lo, hi)
			}
			for _, tol := range []float64{1, 1.5} {
				m, lo, hi, _ := run(ordered(f), true, 0.7, tol)
				fmt.Printf(" | %5.1f (%4.1f-%4.1f)", m, lo, hi)
			}
			fmt.Println()
		}
		return
	}
	total := 0
	for _, f := range fs {
		total += len(f.calls)
	}
	fmt.Printf("I. %s, %d RPC interfaces, %d calls. Window statistics, n=560 (1 ms readings spread over their bin)\n", title, len(fs), total)
	fmt.Printf("%-22s %7s %6s %8s %5s %5s %5s %6s %7s | %9s %10s | %9s %10s %6s\n", "interface", "calls", "zeros", "mean ms", "CV", "p0.1", "p50", "p99",
		"med min", "CVmin iid", "CVmean iid", "CVmin ord", "CVmean ord", "blocks")
	for _, f := range fs {
		x := rts(f)
		a, b, c, d, n := windowStats(f)
		fmt.Printf("%-22s %7d %6d %8.1f %5.2f %5.0f %5.0f %6.0f %7.0f | %9.3f %10.3f | %9.3f %10.3f %6d\n", f.name, len(x), zeros(f), f.mean, cv(x),
			pct(x, 0.001), pct(x, 0.5), pct(x, 0.99), medianMin(f), c, d, a, b, n)
	}
	fmt.Println("\nJ. Closed loop, service times from each interface (rescaled to mean 80 ms): 64 workers, Poisson arrivals,")
	fmt.Println("   4 h, first 30 min discarded, 10 seeds. Cells: rejected % (min-max over seeds) / mean limit")
	type cfg struct {
		name    string
		src     func(*iface) source
		useMean bool
		load    float64
		tol     float64
	}
	dith := func(f *iface) source { return iid(f, true) }
	raw := func(f *iface) source { return iid(f, false) }
	cfgs := []cfg{
		{"iid 70% t1.0 min", dith, false, 0.7, 1}, {"iid 70% t1.0 mean", dith, true, 0.7, 1},
		{"iid 70% t1.5 min", dith, false, 0.7, 1.5}, {"iid 70% t1.5 mean", dith, true, 0.7, 1.5},
		{"iid 50% t1.0 min", dith, false, 0.5, 1}, {"iid 50% t1.0 mean", dith, true, 0.5, 1},
		{"iid 90% t1.0 min", dith, false, 0.9, 1}, {"iid 90% t1.0 mean", dith, true, 0.9, 1},
		{"raw 70% t1.0 min", raw, false, 0.7, 1}, {"no-zero 70% t1.0 min", noZero, false, 0.7, 1},
		{"trim<p0.1 70% t1.0 min", trimLow, false, 0.7, 1}, {"trim<p0.1 90% t1.0 min", trimLow, false, 0.9, 1},
		{"ordered 70% t1.0 min", ordered, false, 0.7, 1}, {"ordered 70% t1.0 mean", ordered, true, 0.7, 1},
	}
	fmt.Println("   readings below the 0.1st percentile (dropped in the trim runs) and records that repeat the timestamp and reading of an earlier one")
	for _, f := range fs {
		fmt.Printf("   %-22s calls %6d  below p0.1 %3d  same timestamp and reading %5d\n", f.name, len(f.calls), len(f.calls)-len(trimmed(f)), len(f.calls)-len(deduped(f)))
	}
	for _, f := range fs {
		fmt.Printf("%s (CV %.2f)\n", f.name, cv(rts(f)))
		for _, c := range cfgs {
			m, lo, hi, lim := run(c.src(f), c.useMean, c.load, c.tol)
			fmt.Printf("   %-24s %5.1f%% (%4.1f-%4.1f) / %4.0f\n", c.name, m, lo, hi, lim)
		}
	}
}
