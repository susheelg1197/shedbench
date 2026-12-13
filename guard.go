package main

import (
	"math"
	"net/http"
	"sync"
	"sync/atomic"
	"time"

	"golang.org/x/time/rate"
)

// Guard is an overload-protection strategy. It wraps the service's HTTP
// handler exactly as middleware does in a real program, so it sees only what
// real middleware sees: the request, the status code and the elapsed time.
type Guard interface {
	Name() string
	Wrap(next http.Handler) http.Handler
	// Limit is the strategy's current concurrency limit, or NaN if it has none.
	Limit() float64
}

// statusWriter remembers the status code a handler wrote.
type statusWriter struct {
	http.ResponseWriter
	code int
}

func (s *statusWriter) WriteHeader(c int) { s.code = c; s.ResponseWriter.WriteHeader(c) }

func reject(w http.ResponseWriter) { w.WriteHeader(http.StatusServiceUnavailable) }

// noGuard admits everything: the "no protection" baseline.
type noGuard struct{}

func (noGuard) Name() string                        { return "none" }
func (noGuard) Limit() float64                      { return math.NaN() }
func (noGuard) Wrap(next http.Handler) http.Handler { return next }

// staticGuard caps requests in flight at a number chosen in advance.
type staticGuard struct {
	limit    int64
	inflight atomic.Int64
}

func (s *staticGuard) Name() string   { return "static" }
func (s *staticGuard) Limit() float64 { return float64(s.limit) }
func (s *staticGuard) Wrap(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if s.inflight.Add(1) > s.limit {
			s.inflight.Add(-1)
			reject(w)
			return
		}
		next.ServeHTTP(w, r)
		s.inflight.Add(-1)
	})
}

// rateGuard is a token-bucket rate limit (golang.org/x/time/rate) set to the
// service's healthy capacity: the common practice of a fixed
// requests-per-second limit taken from a load test.
type rateGuard struct{ l *rate.Limiter }

func (g *rateGuard) Name() string   { return "ratelimit" }
func (g *rateGuard) Limit() float64 { return math.NaN() }
func (g *rateGuard) Wrap(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !g.l.Allow() {
			reject(w)
			return
		}
		next.ServeHTTP(w, r)
	})
}

// aimdRef is a textbook additive-increase, multiplicative-decrease limiter
// that updates on every response. It is a reference point, not a library,
// and unlike the libraries it is told the latency objective.
type aimdRef struct {
	mu       sync.Mutex
	limit    float64
	lo, hi   float64
	inflight int
	slo      time.Duration
}

func (a *aimdRef) Name() string { return "aimd-ref" }
func (a *aimdRef) Limit() float64 {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.limit
}
func (a *aimdRef) Wrap(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		a.mu.Lock()
		if float64(a.inflight) >= a.limit {
			a.mu.Unlock()
			reject(w)
			return
		}
		a.inflight++
		a.mu.Unlock()
		sw := &statusWriter{ResponseWriter: w, code: 200}
		t := time.Now()
		next.ServeHTTP(sw, r)
		ok := sw.code < 500 && time.Since(t) <= a.slo
		a.mu.Lock()
		a.inflight--
		if ok {
			a.limit = math.Min(a.hi, a.limit+1/a.limit)
		} else {
			a.limit = math.Max(a.lo, a.limit*0.9)
		}
		a.mu.Unlock()
	})
}
