package main

import (
	"math"
	"math/rand"
	"sort"
)

// report is what a backend attaches to a response.
type report struct {
	ok     bool    // false: the backend sent nothing
	over   bool    // binary overloaded flag
	delay  float64 // queue delay, s
	util   float64 // busy workers, 0..1
	loss   float64 // share of requests the backend asks proxies to drop
	credit float64 // concurrency limit for this proxy on this backend
}

type outcome int

const (
	okResp   outcome = iota
	rejResp          // backend 503
	lateResp         // the proxy's own timeout (504)
)

// controller decides, per proxy, whether to forward.
type controller interface {
	admit(now float64, inflight int, r *rand.Rand) bool
	done(now, rtt float64, o outcome, b int, rep report)
	tick(now float64) // once a second
}

const (
	maxReject = 0.8
	staleS    = 10.0
	target    = 0.020 // queue-delay target, s
)

func clip(x, a, b float64) float64 { return math.Max(a, math.Min(b, x)) }

type none struct{}

func (none) admit(float64, int, *rand.Rand) bool         { return true }
func (none) done(float64, float64, outcome, int, report) {}
func (none) tick(float64)                                {}

type fixed struct {
	none
	limit int
}

func (f fixed) admit(_ float64, in int, _ *rand.Rand) bool { return in < f.limit }

// admission is Envoy's admission control filter: P = (n - s/thr)/(n+1), capped.
// Source: admission_control.cc and thread_local_controller.cc at 3354616d0a.
type admission struct {
	useFlag bool
	window  int
	req, ok []float64
	n, s    float64
}

func newAdmission(window int, useFlag bool) *admission {
	return &admission{useFlag: useFlag, window: window, req: make([]float64, window), ok: make([]float64, window)}
}
func (a *admission) admit(_ float64, _ int, r *rand.Rand) bool {
	p := (a.n - a.s/0.95) / (a.n + 1)
	return r.Float64() >= math.Min(p, maxReject)
}
func (a *admission) done(_, _ float64, o outcome, _ int, rep report) {
	good := o == okResp && !(a.useFlag && rep.ok && rep.over)
	i := a.window - 1
	a.req[i]++
	a.n++
	if good {
		a.ok[i]++
		a.s++
	}
}
func (a *admission) tick(float64) {
	a.n -= a.req[0]
	a.s -= a.ok[0]
	copy(a.req, a.req[1:])
	copy(a.ok, a.ok[1:])
	a.req[a.window-1], a.ok[a.window-1] = 0, 0
}

// signal is the shared skeleton of the report-driven designs: a reject share p,
// moved once a second by the mean of the last second's samples.
type signal struct {
	kind       string
	blind      bool // do not count own timeouts
	p          float64
	n          int
	over       float64
	delay      float64
	util       float64
	loss       float64
	nrep       int
	lastReport float64
	credit     []float64
	creditAt   []float64
}

func newSignal(kind string, backends int, blind bool) *signal {
	s := &signal{kind: kind, blind: blind, lastReport: -1e9, credit: make([]float64, backends), creditAt: make([]float64, backends)}
	for i := range s.creditAt {
		s.creditAt[i] = -1e9
	}
	return s
}

func (s *signal) admit(now float64, in int, r *rand.Rand) bool {
	if s.kind == "credit" {
		sum := 0.0
		for i, c := range s.credit {
			if now-s.creditAt[i] > staleS {
				return true // some backend never reported or went quiet: fail open
			}
			sum += c
		}
		return float64(in) < sum
	}
	return r.Float64() >= s.p
}

func (s *signal) done(now, _ float64, o outcome, b int, rep report) {
	if o == lateResp {
		if !s.blind && now-s.lastReport <= staleS {
			s.n++
			s.over++
			s.delay += 1
			s.util += 1
		}
		return
	}
	if !rep.ok {
		return
	}
	s.lastReport = now
	s.n++
	s.nrep++
	if rep.over {
		s.over++
	}
	s.delay += rep.delay
	s.util += rep.util
	s.loss += rep.loss
	s.credit[b], s.creditAt[b] = rep.credit, now
}

func (s *signal) tick(now float64) {
	n := float64(s.n)
	switch {
	case now-s.lastReport > staleS:
		s.p -= 0.05
	case s.n == 0:
	case s.kind == "aimd":
		if s.over/n > 0.5 {
			s.p = 1 - (1-s.p)*0.9
		} else {
			s.p -= 0.02
		}
	case s.kind == "qdelay":
		s.p += 0.05 * clip((s.delay/n-target)/target, -1, 2)
	case s.kind == "util":
		s.p += 0.5 * (s.util/n - 0.9)
	case s.kind == "loss":
		if s.nrep > 0 {
			s.p = s.loss / float64(s.nrep)
		}
	}
	s.p = clip(s.p, 0, maxReject)
	s.n, s.nrep, s.over, s.delay, s.util, s.loss = 0, 0, 0, 0, 0, 0
}

func median(a []float64) float64 {
	sort.Float64s(a)
	return a[(len(a)-1)/2]
}

// ewma is the PR 47989 controller at 8779f4b (Go port from shedbench/envoy-check/ewma2,
// checked there against the unmodified C++ file).
type ewma struct {
	est, base       float64
	limit, peak, in int
	wc              int
	s, pend         []float64
	pendSince       float64
	pendEl, last    float64
}

func newEwma() *ewma { return &ewma{est: 3, limit: 3, pendSince: -1e9} }
func (c *ewma) admit(_ float64, in int, _ *rand.Rand) bool {
	if in >= c.limit {
		c.in = in
		return false
	}
	c.in = in + 1
	c.peak = max(c.peak, in+1)
	return true
}
func (c *ewma) done(_, rtt float64, _ outcome, _ int, _ report) { c.in--; c.s = append(c.s, rtt) }
func (c *ewma) baseline(x, el float64) {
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
func (c *ewma) tick(now float64) {
	el := now - c.last
	c.last = now
	demand := float64(c.peak) >= c.est/2
	c.peak = c.in
	enough := len(c.s) >= 10
	if enough || (!demand && now-c.pendSince >= 30) {
		c.pend, c.pendEl = nil, 0
	}
	if len(c.s) == 0 {
		return
	}
	obs, bel := c.s, el
	if !enough {
		if len(c.pend) == 0 {
			c.pendSince = now
		}
		c.pend = append(c.pend, c.s...)
		c.s = c.s[:0]
		c.pendEl += el
		if len(c.pend) < 10 {
			return
		}
		obs, bel = c.pend, c.pendEl
		c.pendEl = 0
	}
	x := math.Max(1e-6, median(obs))
	if enough {
		c.s = c.s[:0]
	} else {
		c.pend = nil
	}
	c.baseline(x, bel)
	if !demand {
		return
	}
	g := clip(c.base*1.25/x, .5, 1)
	t := c.est*g + math.Min(4, c.est*.25)
	c.est = clip(c.est+.2*(t-c.est), 3, 1000)
	c.limit = int(c.est)
}

// gradient is Envoy's shipped controller (gradient_controller.cc at 3354616d0a): p50,
// 1 s update interval, minRTT every 60 s + 15% jitter from 50 requests at concurrency 3, 25% buffer.
type gradient struct {
	limit, saved int
	s            []float64
	minRTT       float64
	probing      bool
	epoch, next  float64
	atMin        int
	r            *rand.Rand
}

func newGradient(r *rand.Rand) *gradient                       { return &gradient{limit: 3, saved: 3, probing: true, r: r} }
func (g *gradient) admit(_ float64, in int, _ *rand.Rand) bool { return in < g.limit }
func (g *gradient) done(now, rtt float64, _ outcome, _ int, _ report) {
	if now-rtt < g.epoch {
		return
	}
	g.s = append(g.s, rtt)
	if g.probing && len(g.s) >= 50 {
		g.minRTT = median(g.s)
		g.s = g.s[:0]
		g.limit, g.probing, g.atMin = g.saved, false, 0
		g.next = now + 60*(1+0.15*g.r.Float64())
	}
}
func (g *gradient) tick(now float64) {
	if g.probing {
		return
	}
	if len(g.s) > 0 {
		x := median(g.s)
		g.s = g.s[:0]
		l := float64(g.limit) * clip(g.minRTT*1.25/x, .5, 2)
		old := g.limit
		g.limit = int(clip(math.Floor(l+math.Sqrt(l)), 3, 1000))
		if old == 3 && g.limit == 3 {
			g.atMin++
		} else {
			g.atMin = 0
		}
	}
	if now >= g.next || g.atMin >= 5 {
		g.probing, g.epoch, g.saved = true, now, g.limit
		g.limit = min(g.limit, 3)
		g.s = g.s[:0]
	}
}
