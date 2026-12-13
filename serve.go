package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"math"
	"math/rand/v2"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

type sample struct {
	MS      int64   `json:"ms"`
	Limit   float64 `json:"limit"`
	InGuard int64   `json:"in_guard"`
	Waiting int64   `json:"waiting"`
}

// phaseStat is what the service measured during one load phase.
type phaseStat struct {
	Started   int64 `json:"started"`
	Completed int64 `json:"completed"`
	BaseNS    int64 `json:"base_ns"` // service time drawn for every started request, divided by the slowdown in force
	OverNS    int64 `json:"over_ns"` // timer overshoot measured on completed requests, same scaling
}

type stats struct {
	Phases  []phaseStat `json:"phases"`
	Samples []sample    `json:"samples"`
}

// service is the system under test: a fixed pool of workers (think database
// connections) in front of work that takes a random time. Healthy capacity
// is workers / mean service time.
//
// It runs in one of two ways, both common in real services:
//   - no deadline: every admitted request is worked on to the end and
//     answered 200, however late, even if the caller has hung up;
//   - enforced deadline: the handler gives each request a time budget and
//     passes it down. When the budget runs out or the caller hangs up, the
//     request leaves the queue or its work is cancelled, the worker is
//     freed, and the answer is 504.
type service struct {
	pool    chan struct{}
	mean    time.Duration
	timeout time.Duration // 0 means no deadline
	slow    atomic.Uint64

	rngMu sync.Mutex
	rng   *rand.Rand
	dist  string

	waiting, inGuard atomic.Int64

	mu      sync.Mutex
	start   time.Time
	samples []sample
	phases  []phaseStat
}

func (s *service) setSlow(f float64) { s.slow.Store(math.Float64bits(f)) }

func (s *service) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	ctx := context.WithoutCancel(r.Context())
	if s.timeout > 0 {
		var cancel context.CancelFunc
		ctx, cancel = context.WithTimeout(r.Context(), s.timeout)
		defer cancel()
	}
	if !s.work(ctx) {
		w.WriteHeader(http.StatusGatewayTimeout)
		return
	}
	w.WriteHeader(http.StatusOK)
}

// work reports whether the request was completed.
func (s *service) work(ctx context.Context) bool {
	s.waiting.Add(1)
	select {
	case s.pool <- struct{}{}:
		s.waiting.Add(-1)
	case <-ctx.Done():
		s.waiting.Add(-1)
		return false
	}
	slow := math.Float64frombits(s.slow.Load())
	s.rngMu.Lock()
	d := time.Duration(s.draw() * float64(s.mean) * slow)
	s.rngMu.Unlock()
	t := time.Now()
	timer := time.NewTimer(d)
	done := true
	select {
	case <-timer.C:
	case <-ctx.Done():
		timer.Stop()
		done = false
	}
	took := time.Since(t)
	<-s.pool
	s.mu.Lock()
	p := &s.phases[len(s.phases)-1]
	p.Started++
	p.BaseNS += int64(float64(d) / slow)
	if done {
		p.Completed++
		p.OverNS += int64(float64(took-d) / slow)
	}
	s.mu.Unlock()
	return done
}

// draw returns a service time as a multiple of the mean (mean 1). Caller holds rngMu.
func (s *service) draw() float64 {
	switch s.dist {
	case "lognormal": // sigma 0.5: coefficient of variation about 0.53, minimum well above zero
		const sigma = 0.5
		return math.Exp(s.rng.NormFloat64()*sigma - sigma*sigma/2)
	case "uniform": // within 10% of the mean
		return 0.9 + 0.2*s.rng.Float64()
	default:
		return s.rng.ExpFloat64()
	}
}

func serveMain(args []string) {
	fs := flag.NewFlagSet("serve", flag.ExitOnError)
	guardName := fs.String("guard", "none", "strategy to put in front of the service")
	workers := fs.Int("workers", 8, "worker pool size")
	mean := fs.Duration("service", 10*time.Millisecond, "mean service time")
	slo := fs.Duration("slo", 100*time.Millisecond, "latency objective (used by the reference strategy and, with -enforce-deadline, by the service)")
	seed := fs.Uint64("seed", 1, "random seed for service times")
	dist := fs.String("dist", "exp", "service time distribution: exp, lognormal or uniform")
	enforce := fs.Bool("enforce-deadline", false, "service gives each request the latency objective as a time budget and answers 504 when it runs out")
	fs.Parse(args)

	capacity := float64(*workers) / mean.Seconds()
	g := newGuard(*guardName, *workers, capacity, *slo)
	if g == nil {
		fmt.Fprintf(os.Stderr, "unknown guard %q\n", *guardName)
		os.Exit(2)
	}
	s := &service{
		pool:   make(chan struct{}, *workers),
		mean:   *mean,
		dist:   *dist,
		rng:    rand.New(rand.NewPCG(*seed, 7)),
		start:  time.Now(),
		phases: make([]phaseStat, 1),
	}
	s.setSlow(1)
	if *enforce {
		s.timeout = *slo
	}
	guarded := g.Wrap(s)

	go func() { // sample the strategy's state ten times a second
		for range time.Tick(100 * time.Millisecond) {
			s.mu.Lock()
			s.samples = append(s.samples, sample{
				MS: time.Since(s.start).Milliseconds(), Limit: g.Limit(),
				InGuard: s.inGuard.Load(), Waiting: s.waiting.Load(),
			})
			s.mu.Unlock()
		}
	}()

	mux := http.NewServeMux()
	mux.HandleFunc("/work", func(w http.ResponseWriter, r *http.Request) {
		s.inGuard.Add(1)
		guarded.ServeHTTP(w, r)
		s.inGuard.Add(-1)
	})
	mux.HandleFunc("/ctl/ping", func(w http.ResponseWriter, r *http.Request) {})
	mux.HandleFunc("/ctl/start", func(w http.ResponseWriter, r *http.Request) {
		s.mu.Lock()
		s.start = time.Now()
		s.samples = nil
		s.phases = nil
		s.mu.Unlock()
	})
	// /ctl/phase marks the start of a load phase and sets its slowdown.
	mux.HandleFunc("/ctl/phase", func(w http.ResponseWriter, r *http.Request) {
		f, err := strconv.ParseFloat(r.URL.Query().Get("f"), 64)
		if err != nil || f <= 0 {
			http.Error(w, "bad f", http.StatusBadRequest)
			return
		}
		s.setSlow(f)
		s.mu.Lock()
		s.phases = append(s.phases, phaseStat{})
		s.mu.Unlock()
	})
	mux.HandleFunc("/ctl/stats", func(w http.ResponseWriter, r *http.Request) {
		s.mu.Lock()
		st := stats{Phases: s.phases, Samples: s.samples}
		for i := range st.Samples { // JSON has no NaN
			if math.IsNaN(st.Samples[i].Limit) {
				st.Samples[i].Limit = -1
			}
		}
		b, _ := json.Marshal(st)
		s.mu.Unlock()
		w.Write(b)
	})

	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	srv := &http.Server{Handler: mux}
	srv.Protocols = new(http.Protocols)
	srv.Protocols.SetHTTP1(true)
	srv.Protocols.SetUnencryptedHTTP2(true)
	// The stream limit is raised so that the HTTP/2 layer never becomes a
	// hidden second limiter; only the strategy under test sheds load.
	srv.HTTP2 = &http.HTTP2Config{MaxConcurrentStreams: 1 << 20}
	fmt.Printf("PORT %d\n", ln.Addr().(*net.TCPAddr).Port)

	go func() { // exit when the parent goes away
		io.Copy(io.Discard, os.Stdin)
		os.Exit(0)
	}()
	fmt.Fprintln(os.Stderr, srv.Serve(ln))
}
