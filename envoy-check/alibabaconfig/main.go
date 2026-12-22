// Discrete-event model of Envoy's adaptive_concurrency gradient controller
// (ported from gradient_controller.cc, main branch, read 2026-12-15) in front
// of a k-worker FIFO service with open-loop Poisson arrivals.
// This is a MODEL, not a run of Envoy. Differences: exact quantiles instead of
// Envoy's log-linear histogram; no network time; no retries.
package main

import (
	"container/heap"
	"fmt"
	"math"
	"math/rand"
	"sort"
	"sync"
)

type cfg struct {
	dist   string
	sigma  float64
	pct    float64
	count  int
	oracle bool // fixed minRTT at the true service-time percentile
	load   float64
}

var workers = 500

// Alibaba Cloud Service Mesh guide, read 2026-12-15: p60, 100 samples, min_concurrency 50 (also the floor),
// max 500, update 15 s, minRTT every 60 s, jitter 15, buffer 25.
const (
	probeC   = 50
	floorC   = 50
	mean     = 80.0 // ms
	update   = 15000.0
	interval = 60000.0
	jitter   = 0.15
	buffer   = 0.25
	maxC     = 500
	dur      = 1260000.0
	warm     = 60000.0
)

type ev struct {
	t    float64
	kind int // 0 arrival 1 done 2 sample timer 3 minRTT timer
	sent float64
	gen  int
}
type pq []ev

func (p pq) Len() int            { return len(p) }
func (p pq) Less(i, j int) bool  { return p[i].t < p[j].t }
func (p pq) Swap(i, j int)       { p[i], p[j] = p[j], p[i] }
func (p *pq) Push(x interface{}) { *p = append(*p, x.(ev)) }
func (p *pq) Pop() interface{}   { o := *p; x := o[len(o)-1]; *p = o[:len(o)-1]; return x }

func draw(c cfg, r *rand.Rand) float64 {
	if c.dist == "exp" {
		return r.ExpFloat64() * mean
	}
	return mean * math.Exp(c.sigma*r.NormFloat64()-c.sigma*c.sigma/2)
}
func quant(x []float64, p float64) float64 {
	sort.Float64s(x)
	i := int(math.Ceil(p*float64(len(x)))) - 1
	if i < 0 {
		i = 0
	}
	return x[i]
}

type res struct {
	rejSteady, rejMeas, offered float64
	minuteRej                   []float64 // steady rejection share per minRTT epoch
}

func run(c cfg, seed int64) res {
	r := rand.New(rand.NewSource(seed))
	rate := c.load * float64(workers) / mean
	var q pq
	push := func(e ev) { heap.Push(&q, e) }
	limit, deferred, out, busy, consec := probeC, 0, 0, 0, 0
	inWin := false
	epoch, minRTT := 0.0, 0.0
	var samples, wait []float64
	sg, mg := 0, 0
	var R res
	var eo, er float64
	armS := func(t float64) { sg++; push(ev{t: t + update, kind: 2, gen: sg}) }
	armM := func(t, d float64) { mg++; push(ev{t: t + d, kind: 3, gen: mg}) }
	set := func(t float64, n int) {
		old := limit
		limit = n
		if !inWin && old == floorC && n == floorC {
			consec++
		} else {
			consec = 0
		}
		if consec >= 5 && !c.oracle {
			armM(t, 0)
		}
	}
	enter := func(t float64) {
		if inWin {
			return
		}
		if eo > 0 && t > warm {
			R.minuteRej = append(R.minuteRej, er/eo)
		}
		eo, er = 0, 0
		deferred = limit
		inWin = true
		n := limit
		if n > probeC {
			n = probeC
		}
		set(t, n)
		samples = samples[:0]
		epoch = t
	}
	if c.oracle {
		big := make([]float64, 1000000)
		for i := range big {
			big[i] = draw(c, r)
		}
		minRTT = quant(big, c.pct)
	} else {
		enter(0)
	}
	armS(0)
	push(ev{t: r.ExpFloat64() / rate})
	for len(q) > 0 {
		e := heap.Pop(&q).(ev)
		if e.t > dur {
			break
		}
		switch e.kind {
		case 0:
			push(ev{t: e.t + r.ExpFloat64()/rate})
			cnt := e.t > warm
			if cnt {
				R.offered++
			}
			if !inWin {
				eo++
			}
			if out >= limit {
				if !inWin {
					er++
				}
				if cnt && inWin {
					R.rejMeas++
				} else if cnt {
					R.rejSteady++
				}
				continue
			}
			out++
			if busy < workers {
				busy++
				push(ev{t: e.t + draw(c, r), kind: 1, sent: e.t})
			} else {
				wait = append(wait, e.t)
			}
		case 1:
			out--
			if len(wait) > 0 {
				s := wait[0]
				wait = wait[1:]
				push(ev{t: e.t + draw(c, r), kind: 1, sent: s})
			} else {
				busy--
			}
			if e.sent < epoch {
				continue
			}
			samples = append(samples, e.t-e.sent)
			if inWin && len(samples) >= c.count {
				minRTT = quant(samples, c.pct)
				samples = samples[:0]
				set(e.t, deferred)
				inWin = false
				armM(e.t, interval*(1+jitter*r.Float64()))
				armS(e.t)
			}
		case 2:
			if e.gen != sg || inWin {
				continue
			}
			if len(samples) > 0 {
				s := quant(samples, c.pct)
				samples = samples[:0]
				g := math.Max(.5, math.Min(2, minRTT*(1+buffer)/s))
				l := float64(limit) * g
				n := int(l + math.Sqrt(l))
				if n > maxC {
					n = maxC
				}
				if n < floorC {
					n = floorC
				}
				set(e.t, n)
			}
			armS(e.t)
		case 3:
			if e.gen == mg {
				enter(e.t)
			}
		}
	}
	return R
}

func main() {
	fmt.Println("ALIBABA CLOUD GUIDE SETTINGS, 80 ms mean, 20 seeds x 20 min, 70% load. Model only, no retries.")
	fmt.Println("workers dist  count baseline | steady rejects | during minRTT window")
	for _, workers = range []int{500, 100} {
		for _, d := range []cfg{{dist: "lognormal", sigma: .25}, {dist: "lognormal", sigma: .5}, {dist: "lognormal", sigma: 1}} {
			for _, m := range []int{100, 500, 0} {
				c := d
				c.load, c.pct, c.count, c.oracle = .7, .6, m, m == 0
				rs := make([]res, 20)
				var wg sync.WaitGroup
				for i := range rs {
					wg.Add(1)
					go func(i int) { defer wg.Done(); rs[i] = run(c, int64(i+1)) }(i)
				}
				wg.Wait()
				var s, w, o float64
				for _, x := range rs {
					s, w, o = s+x.rejSteady, w+x.rejMeas, o+x.offered
				}
				b := "sampled"
				if c.oracle {
					b = "true"
				}
				fmt.Printf("%5d   %.2f  %5d %8s | %6.2f%% | %6.2f%%\n", workers, c.sigma, m, b, 100*s/o, 100*w/o)
			}
		}
	}
}
