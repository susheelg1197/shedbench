// Sweep: Gradient2Limit limit after 120 healthy windows, fed the window minimum
// versus the window average, for several latency spreads. go run ./repro/sweep
package main

import (
	"fmt"
	"math"
	"math/rand/v2"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
)

func main() {
	draws := []struct {
		name string
		f    func(r *rand.Rand) float64
	}{
		{"uniform +-10%", func(r *rand.Rand) float64 { return 0.9 + 0.2*r.Float64() }},
		{"lognormal sigma 0.25", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64()*0.25 - 0.03125) }},
		{"lognormal sigma 0.5", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64()*0.5 - 0.125) }},
		{"lognormal sigma 1.0", func(r *rand.Rand) float64 { return math.Exp(r.NormFloat64() - 0.5) }},
		{"exponential", func(r *rand.Rand) float64 { return r.ExpFloat64() }},
		{"5 ms floor + exponential", func(r *rand.Rand) float64 { return 0.0625 + 0.9375*r.ExpFloat64() }},
	}
	fmt.Printf("%-26s %12s %12s\n", "latency (mean 80 ms)", "fed minimum", "fed average")
	for _, d := range draws {
		var sums [2]float64
		const seeds = 20
		for s := uint64(0); s < seeds; s++ {
			r := rand.New(rand.NewPCG(s, 9))
			a := limit.NewDefaultGradient2Limit("a", limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
			b := limit.NewDefaultGradient2Limit("b", limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
			for w := 0; w < 120; w++ {
				lo, sum := math.MaxFloat64, 0.0
				for i := 0; i < 300; i++ {
					v := 80e6 * d.f(r)
					lo, sum = math.Min(lo, v), sum+v
				}
				a.OnSample(0, int64(lo)+1, a.EstimatedLimit(), false)
				b.OnSample(0, int64(sum/300), b.EstimatedLimit(), false)
			}
			sums[0] += float64(a.EstimatedLimit())
			sums[1] += float64(b.EstimatedLimit())
		}
		fmt.Printf("%-26s %12.0f %12.0f\n", d.name, sums[0]/seeds, sums[1]/seeds)
	}
}
