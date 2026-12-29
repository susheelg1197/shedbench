// How noisy is the mean response time of a one-second window on a full server, and does that noise explain
// where the limit settles at tolerance 1? See ../DRIFT-NOISE-PREDICTIONS.md, "Why the levels are higher".
package main

import (
	"container/heap"
	"fmt"
	"math"
	"math/rand"
)

type job struct{ end, sent float64 }
type jobs []job

func (h jobs) Len() int           { return len(h) }
func (h jobs) Less(i, j int) bool { return h[i].end < h[j].end }
func (h jobs) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *jobs) Push(x any)        { *h = append(*h, x.(job)) }
func (h *jobs) Pop() any          { o := *h; x := o[len(o)-1]; *h = o[:len(o)-1]; return x }

const mean = 0.08

// full runs a first-come-first-served server that always has `limit()` requests in it, and calls window with the
// mean response time of each second.
func full(sigma float64, workers int, seconds float64, seed int64, limit func() float64, window func(t, s float64)) {
	r := rand.New(rand.NewSource(seed))
	draw := func() float64 { return mean * math.Exp(sigma*r.NormFloat64()-sigma*sigma/2) }
	var h jobs
	var wait []float64
	in, next, sum, n, t := 0, 1.0, 0.0, 0.0, 0.0
	for {
		for float64(in) < math.Floor(limit()) {
			in++
			if len(h) < workers {
				heap.Push(&h, job{t + draw(), t})
			} else {
				wait = append(wait, t)
			}
		}
		j := heap.Pop(&h).(job)
		t = j.end
		in--
		sum += t - j.sent
		n++
		if len(wait) > 0 {
			heap.Push(&h, job{t + draw(), wait[0]})
			wait = wait[1:]
		}
		if t > next {
			window(t, sum/n)
			sum, n, next = 0, 0, t+1
			if t > seconds {
				return
			}
		}
	}
}

// fixed returns the relative noise of the window mean and E[1-g] with the baseline at the long-run mean.
func fixed(sigma float64, workers int, limit float64) (noise, drop float64) {
	var x []float64
	for seed := int64(1); seed <= 4; seed++ {
		full(sigma, workers, 10800, seed, func() float64 { return limit }, func(t, s float64) {
			if t > 60 {
				x = append(x, s)
			}
		})
	}
	m, v := 0.0, 0.0
	for _, s := range x {
		m += s / float64(len(x))
	}
	for _, s := range x {
		v += (s - m) * (s - m) / float64(len(x))
		drop += math.Max(0, 1-m/s) / float64(len(x))
	}
	return math.Sqrt(v) / m, drop
}

// loop runs the update rule at tolerance 1 from `start` for 14 hours and averages hours 2 to 14: the limit and E[1-g].
func loop(sigma float64, workers int, q, start float64) (level, drop float64) {
	for seed := int64(1); seed <= 4; seed++ {
		e, l, n := start, 0.0, 0.0
		var a, b float64
		full(sigma, workers, 50400, 10+seed, func() float64 { return e }, func(t, s float64) {
			if l == 0 {
				l = start * mean / float64(workers)
			}
			l += (s - l) * 2 / 601
			g := math.Max(.5, math.Min(1, l/s))
			if t > 7200 {
				a, b, n = a+e, b+1-g, n+1
			}
			e = .8*e + .2*(g*e+q)
		})
		level, drop = level+a/n/4, drop+b/n/4
	}
	return
}

func main() {
	fmt.Println("noise of the window mean, % of the mean: independent requests, full server | fixed point: independent, full server | level in the closed loop, q/E[1-g] there")
	for _, c := range []struct {
		name           string
		sigma          float64
		workers        int
		q, independent float64
	}{{"N1", 1, 64, 4, 230}, {"N2", 1, 64, 8, 461}, {"N3", 1, 128, 4, 319}, {"N6", .5, 64, 4, 543}} {
		at, noise := c.independent, 0.0
		for i := 0; i < 5; i++ {
			var d float64
			noise, d = fixed(c.sigma, c.workers, math.Round(at))
			at = c.q / d
		}
		level, d := loop(c.sigma, c.workers, c.q, at)
		iid := math.Sqrt((math.Exp(c.sigma*c.sigma) - 1) * mean / float64(c.workers))
		fmt.Printf("%s sigma %.1f, allowance %.0f, %d workers: %.2f %.2f | %.0f %.0f | %.0f %.0f\n", c.name, c.sigma, c.q, c.workers, 100*iid, 100*noise, c.independent, at, level, c.q/d)
	}
}
