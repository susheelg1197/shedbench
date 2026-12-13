// Reproducer: Gradient2Limit behind the library's DefaultLimiter stays at its
// minimum limit on a healthy service whose latency varies from request to request.
//
// Part 1 uses only the limit algorithm, no clocks: the same latency samples are
// summarised per window either by their minimum (what limiter.DefaultLimiter
// passes to every limit) or by their average (what the Gradient2Limit doc comment
// says the algorithm expects, and what limit.WindowedLimit passes).
//
// Part 2 runs the real limiter.DefaultLimiter with library defaults against a
// simulated service that is never overloaded.
//
//	go run ./repro/gradient2
package main

import (
	"context"
	"fmt"
	"math"
	"math/rand/v2"
	"sync"
	"time"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
	"github.com/platinummonkey/go-concurrency-limits/limiter"
	"github.com/platinummonkey/go-concurrency-limits/strategy"
)

// latency draws a lognormal latency with the given mean (sigma 0.5, CV about 0.53).
func latency(r *rand.Rand, mean time.Duration) time.Duration {
	const sigma = 0.5
	return time.Duration(float64(mean) * math.Exp(r.NormFloat64()*sigma-sigma*sigma/2))
}

func newG2() *limit.Gradient2Limit {
	return limit.NewDefaultGradient2Limit("g2", limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
}

func part1() {
	fmt.Println("Part 1: algorithm only. 120 windows of 300 samples, mean latency 80 ms, never overloaded.")
	fmt.Println("window   limit(min RTT per window)   limit(average RTT per window)")
	r := rand.New(rand.NewPCG(1, 2))
	byMin, byAvg := newG2(), newG2()
	for w := 1; w <= 120; w++ {
		lo, sum := int64(math.MaxInt64), int64(0)
		for i := 0; i < 300; i++ {
			d := int64(latency(r, 80*time.Millisecond))
			lo, sum = min(lo, d), sum+d
		}
		// inFlight equals the limit: the limiter is the only thing holding traffic back.
		byMin.OnSample(0, lo, byMin.EstimatedLimit(), false)
		byAvg.OnSample(0, sum/300, byAvg.EstimatedLimit(), false)
		if w == 1 || w%20 == 0 {
			fmt.Printf("%6d   %25d   %29d\n", w, byMin.EstimatedLimit(), byAvg.EstimatedLimit())
		}
	}
}

func part2() {
	fmt.Println("\nPart 2: limiter.DefaultLimiter with library defaults (1 s window, 100 samples), 30 s.")
	fmt.Println("Service: 64 workers, 80 ms mean latency. Offered: 560 requests/s (70% of capacity).")
	g2 := newG2()
	l, err := limiter.NewDefaultLimiter(g2, 1e9, 1e9, 1e5, 100,
		strategy.NewSimpleStrategy(g2.EstimatedLimit()), limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	if err != nil {
		panic(err)
	}
	workers := make(chan struct{}, 64)
	var mu sync.Mutex
	r := rand.New(rand.NewPCG(3, 4))
	var ok, rejected int
	start := time.Now()
	tick := time.NewTicker(time.Second / 560)
	defer tick.Stop()
	fmt.Println("second   limit   accepted/s   rejected/s")
	for next := 1; time.Since(start) < 30*time.Second; {
		<-tick.C
		if s := int(time.Since(start).Seconds()); s >= next {
			mu.Lock()
			if next%5 == 0 {
				fmt.Printf("%6d   %5d   %10d   %10d\n", next, g2.EstimatedLimit(), ok, rejected)
			}
			ok, rejected = 0, 0
			mu.Unlock()
			next = s + 1
		}
		token, accepted := l.Acquire(context.Background())
		mu.Lock()
		if !accepted {
			rejected++
			mu.Unlock()
			continue
		}
		ok++
		d := latency(r, 80*time.Millisecond)
		mu.Unlock()
		go func() {
			workers <- struct{}{}
			time.Sleep(d)
			<-workers
			token.OnSuccess()
		}()
	}
}

func main() {
	part1()
	part2()
}
