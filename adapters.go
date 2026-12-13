package main

import (
	"net/http"
	"time"

	"github.com/bohde/codel"
	"github.com/failsafe-go/failsafe-go/adaptivelimiter"
	"github.com/failsafe-go/failsafe-go/failsafehttp"
	"github.com/platinummonkey/go-concurrency-limits/core"
	gclhttp "github.com/platinummonkey/go-concurrency-limits/http"
	gcllimit "github.com/platinummonkey/go-concurrency-limits/limit"
	gcllimiter "github.com/platinummonkey/go-concurrency-limits/limiter"
	"github.com/platinummonkey/go-concurrency-limits/strategy"
)

// Published libraries. Where a library ships its own HTTP server middleware,
// that middleware is used unchanged, so the signals it receives (success,
// drop, latency) are decided by the library's code and not by this harness.
// Settings are the library's defaults. Where a library has neither, that is
// said next to the code.

// gclGuard is github.com/platinummonkey/go-concurrency-limits (the Go port of
// Netflix's concurrency-limits) behind its own http.NewServerMiddleware. Its
// default classifier counts 1xx-3xx as success and 429/5xx as a drop.
type gclGuard struct {
	name string
	l    *gcllimiter.DefaultLimiter
}

func (g *gclGuard) Name() string   { return g.name }
func (g *gclGuard) Limit() float64 { return float64(g.l.EstimatedLimit()) }
func (g *gclGuard) Wrap(next http.Handler) http.Handler {
	return gclhttp.NewServerMiddleware(gclhttp.WithName(g.name), gclhttp.WithLimiter(g.l))(next)
}

// newGCL builds a limiter around one of the library's limit algorithms. The
// sampling window values passed by the callers below are the library's own
// defaults (limiter/default.go): a 1 s window, at least 100 samples.
func newGCL(name string, lim core.Limit, windowNS int64, minSamples int) Guard {
	l, err := gcllimiter.NewDefaultLimiter(lim, windowNS, windowNS, 1e5, minSamples,
		strategy.NewSimpleStrategy(lim.EstimatedLimit()),
		gcllimit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	if err != nil {
		panic(err)
	}
	return &gclGuard{name: name, l: l}
}

func gclVegas() Guard { // the algorithm the library picks when none is given
	return newGCL("gcl-vegas", gcllimit.NewDefaultVegasLimit("vegas", gcllimit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance), 1e9, 100)
}
func gclGradient2() Guard {
	return newGCL("gcl-gradient2", gcllimit.NewDefaultGradient2Limit("gradient2", gcllimit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance), 1e9, 100)
}
func gclAIMD() Guard {
	return newGCL("gcl-aimd", gcllimit.NewDefaultAIMDLimit("aimd", core.EmptyMetricRegistryInstance), 1e9, 100)
}

// gclAIMDFastWindow is NOT a default configuration. It exists only to test
// one explanation of gcl-aimd's behaviour: that the sampling window (one
// limit change per window), not the AIMD rule, sets how fast it recovers.
func gclAIMDFastWindow() Guard {
	return newGCL("gcl-aimd-fastwin", gcllimit.NewDefaultAIMDLimit("aimd", core.EmptyMetricRegistryInstance), 1e8, 10)
}

// failsafeGuard is failsafe-go's adaptive limiter at NewWithDefaults, behind
// the library's own failsafehttp.NewHandler. It answers 429 when full.
type failsafeGuard struct {
	l adaptivelimiter.AdaptiveLimiter[*http.Response]
}

func newFailsafe() Guard {
	return &failsafeGuard{l: adaptivelimiter.NewWithDefaults[*http.Response]()}
}
func (f *failsafeGuard) Name() string   { return "failsafe" }
func (f *failsafeGuard) Limit() float64 { return float64(f.l.Limit()) }
func (f *failsafeGuard) Wrap(next http.Handler) http.Handler {
	return failsafehttp.NewHandler(next, f.l)
}

// codelGuard is github.com/bohde/codel: a fixed concurrency limit with a
// CoDel-managed waiting queue. The library ships no middleware and no
// defaults. Queue length and target latency are the values in its README
// example; the concurrency is set to the worker pool size, because the
// library is documented as a lock around a fixed resource.
type codelGuard struct {
	l *codel.Lock
	n int
}

func newCodel(workers int) Guard {
	return &codelGuard{n: workers, l: codel.New(codel.Options{
		MaxPending:     100,
		MaxOutstanding: workers,
		TargetLatency:  5 * time.Millisecond,
	})}
}
func (c *codelGuard) Name() string   { return "codel" }
func (c *codelGuard) Limit() float64 { return float64(c.n) }
func (c *codelGuard) Wrap(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if err := c.l.Acquire(r.Context()); err != nil {
			reject(w)
			return
		}
		next.ServeHTTP(w, r)
		c.l.Release()
	})
}
