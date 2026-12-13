// Experiments for the short paper on the window statistic fed to gradient limiters.
// Algorithm only (no clocks): the real Gradient2Limit from go-concurrency-limits v1.0.2
// is driven with synthetic latency windows from a service that is never overloaded.
// go run ./repro/paper
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
	"sort"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
)

type dist struct {
	name string
	f    func(r *rand.Rand) float64 // mean 1
}

var dists = []dist{
	{"uniform +-10%", func(r *rand.Rand) float64 { return 0.9 + 0.2*r.Float64() }},
	{"lognormal s=0.25", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64()*0.25 - 0.03125) }},
	{"lognormal s=0.5", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64()*0.5 - 0.125) }},
	{"lognormal s=1.0", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64() - 0.5) }},
	{"exponential", func(r *rand.Rand) float64 { return r.ExpFloat64() }},
	{"floor + exponential", func(r *rand.Rand) float64 { return 0.0625 + 0.9375*r.ExpFloat64() }},
}

const meanNS = 80e6

func window(d dist, r *rand.Rand, n int) (lo, avg, p50, p90 float64) {
	v := make([]float64, n)
	sum := 0.0
	for i := range v {
		v[i] = meanNS * d.f(r)
		sum += v[i]
	}
	sort.Float64s(v)
	return v[0], sum / float64(n), v[n/2], v[n*9/10]
}

func cv(x []float64) float64 {
	m, s := 0.0, 0.0
	for _, v := range x {
		m += v
	}
	m /= float64(len(x))
	for _, v := range x {
		s += (v - m) * (v - m)
	}
	return math.Sqrt(s/float64(len(x))) / m
}

func newLimit(tol float64) *limit.Gradient2Limit {
	l, err := limit.NewGradient2LimitWithRTTTolerance("g", 20, 200, 20, func(int) int { return 4 }, 0.2, 600, tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	if err != nil {
		panic(err)
	}
	return l
}

// run returns the mean final limit and the share of windows whose limit went down.
func run(d dist, n, stat int, tol float64) (float64, float64) {
	const seeds, windows = 20, 120
	final, down := 0.0, 0.0
	for s := uint64(0); s < seeds; s++ {
		r := rand.New(rand.NewPCG(s, 9))
		l := newLimit(tol)
		for w := 0; w < windows; w++ {
			lo, avg, p50, p90 := window(d, r, n)
			x := [4]float64{lo, avg, p50, p90}[stat]
			before := l.EstimatedLimit()
			l.OnSample(0, int64(x)+1, before, false)
			if l.EstimatedLimit() < before {
				down++
			}
		}
		final += float64(l.EstimatedLimit())
	}
	return final / seeds, down / (seeds * windows)
}

// equilibrium compares the limit after many windows (cap raised to 10000, floor 1) with the
// prediction q / E[1-g], where g = clamp(tol*long/short, 0.5, 1) and long is taken as the
// mean of the fed statistic.
func equilibrium(d dist, n, stat int, tol float64) (sim, pred float64) {
	r := rand.New(rand.NewPCG(7, 9))
	l, _ := limit.NewGradient2LimitWithRTTTolerance("g", 20, 10000, 1, func(int) int { return 4 }, 0.2, 600, tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	const windows = 20000
	xs := make([]float64, windows)
	tail := 0.0
	for w := 0; w < windows; w++ {
		lo, avg, p50, p90 := window(d, r, n)
		xs[w] = [4]float64{lo, avg, p50, p90}[stat]
		l.OnSample(0, int64(xs[w])+1, l.EstimatedLimit(), false)
		if w >= windows/2 {
			tail += float64(l.EstimatedLimit())
		}
	}
	m := 0.0
	for _, x := range xs {
		m += x
	}
	m /= windows
	loss := 0.0
	for _, x := range xs {
		loss += 1 - math.Max(0.5, math.Min(1, tol*m/x))
	}
	loss /= windows
	if loss == 0 {
		return tail / (windows / 2), math.Inf(1)
	}
	return tail / (windows / 2), 4 / loss
}

func main() {
	stats := []string{"min", "mean", "p50", "p90"}

	fmt.Println("E. Long-run limit (no cap, 20000 windows, n=300, tolerance 1.0): simulated vs predicted q/E[1-g]")
	fmt.Printf("%-20s %22s %22s\n", "latency", "min (sim / pred)", "mean (sim / pred)")
	for _, d := range dists {
		a, pa := equilibrium(d, 300, 0, 1.0)
		b, pb := equilibrium(d, 300, 1, 1.0)
		fmt.Printf("%-20s %10.0f / %-10.0f %10.0f / %-10.0f\n", d.name, a, pa, b, pb)
	}
	fmt.Println()

	fmt.Println("A. Coefficient of variation of the window statistic (2000 windows)")
	fmt.Printf("%-20s %6s %8s %8s %8s %8s\n", "latency", "n", "min", "mean", "p50", "p90")
	for _, d := range dists {
		for _, n := range []int{30, 300, 3000} {
			r := rand.New(rand.NewPCG(1, 2))
			var xs [4][]float64
			for w := 0; w < 2000; w++ {
				lo, avg, p50, p90 := window(d, r, n)
				for i, x := range [4]float64{lo, avg, p50, p90} {
					xs[i] = append(xs[i], x)
				}
			}
			fmt.Printf("%-20s %6d %8.3f %8.3f %8.3f %8.3f\n", d.name, n, cv(xs[0]), cv(xs[1]), cv(xs[2]), cv(xs[3]))
		}
	}

	fmt.Println("\nB. Limit after 120 healthy windows (start 20, cap 200), n=300, tolerance 1.0; share of windows that lowered the limit")
	fmt.Printf("%-20s", "latency")
	for _, s := range stats {
		fmt.Printf(" %12s", s)
	}
	fmt.Println()
	for _, d := range dists {
		fmt.Printf("%-20s", d.name)
		for i := range stats {
			f, dn := run(d, 300, i, 1.0)
			fmt.Printf("  %4.0f (%3.0f%%)", f, dn*100)
		}
		fmt.Println()
	}

	fmt.Println("\nC. Limit after 120 windows fed the minimum, by samples per window (tolerance 1.0)")
	fmt.Printf("%-20s %8s %8s %8s %8s\n", "latency", "n=30", "n=300", "n=3000", "n=30000")
	for _, d := range dists {
		fmt.Printf("%-20s", d.name)
		for _, n := range []int{30, 300, 3000, 30000} {
			f, _ := run(d, n, 0, 1.0)
			fmt.Printf(" %8.0f", f)
		}
		fmt.Println()
	}

	fmt.Println("\nD. Limit after 120 windows by rttTolerance, n=300 (min / mean)")
	fmt.Printf("%-20s %14s %14s %14s\n", "latency", "tol 1.0", "tol 1.5", "tol 2.0")
	for _, d := range dists {
		fmt.Printf("%-20s", d.name)
		for _, tol := range []float64{1.0, 1.5, 2.0} {
			a, _ := run(d, 300, 0, tol)
			b, _ := run(d, 300, 1, tol)
			fmt.Printf("    %4.0f / %4.0f", a, b)
		}
		fmt.Println()
	}
}
