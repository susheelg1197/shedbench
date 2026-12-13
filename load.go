package main

import (
	"bufio"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"math"
	"math/rand/v2"
	"net/http"
	"os"
	"os/exec"
	"sort"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type phase struct {
	dur  time.Duration
	mult float64 // offered load as a multiple of healthy capacity
	slow float64 // service-time multiplier during this phase
}

func parsePhases(s string) ([]phase, error) {
	var out []phase
	for _, part := range strings.Split(s, ",") {
		bits := strings.Split(strings.TrimSpace(part), "@")
		if len(bits) != 2 && len(bits) != 3 {
			return nil, fmt.Errorf("bad phase %q, want like 10s@0.5 or 10s@0.5@3", part)
		}
		d, err := time.ParseDuration(bits[0])
		if err != nil {
			return nil, err
		}
		m, err := strconv.ParseFloat(bits[1], 64)
		if err != nil {
			return nil, err
		}
		slow := 1.0
		if len(bits) == 3 {
			if slow, err = strconv.ParseFloat(bits[2], 64); err != nil {
				return nil, err
			}
		}
		out = append(out, phase{d, m, slow})
	}
	return out, nil
}

// bucket holds one second of outcomes, keyed by when each request was
// scheduled to arrive. With retries, a "request" is the caller's whole try.
type bucket struct {
	offered, good, rejected, late, attempts int
	lat                                     []time.Duration
}

func pct(d []time.Duration, p float64) float64 {
	if len(d) == 0 {
		return 0
	}
	sort.Slice(d, func(i, j int) bool { return d[i] < d[j] })
	return float64(d[int(p*float64(len(d)-1))]) / float64(time.Millisecond)
}

func runMain(args []string) {
	fs := flag.NewFlagSet("run", flag.ExitOnError)
	guardName := fs.String("guard", "none", "strategy name")
	scenario := fs.String("scenario", "custom", "label written to the output")
	repeat := fs.Int("repeat", 1, "repeat number; also seeds arrivals and service times")
	workers := fs.Int("workers", 8, "server worker pool size")
	service := fs.Duration("service", 10*time.Millisecond, "mean service time")
	deadline := fs.Duration("deadline", 100*time.Millisecond, "caller gives up on an attempt after this long")
	phaseStr := fs.String("phases", "5s@0.5,10s@2.0,10s@0.5", "load phases: duration@multiple-of-capacity[@slowdown]")
	retries := fs.Int("retries", 0, "extra attempts after a rejection or timeout")
	backoff := fs.Duration("backoff", 20*time.Millisecond, "base wait before a retry (jittered up to 2x)")
	dist := fs.String("dist", "exp", "service time distribution: exp, lognormal or uniform")
	enforce := fs.Bool("enforce-deadline", false, "service enforces the deadline itself and answers 504 when it runs out")
	fs.Parse(args)

	phases, err := parsePhases(*phaseStr)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}

	// Start the service as a separate process and talk to it over TCP.
	self, _ := os.Executable()
	cmd := exec.Command(self, "serve", "-guard", *guardName, "-workers", strconv.Itoa(*workers),
		"-service", service.String(), "-slo", deadline.String(),
		"-seed", strconv.Itoa(*repeat), fmt.Sprintf("-enforce-deadline=%v", *enforce), "-dist", *dist)
	cmd.Stderr = os.Stderr
	stdin, _ := cmd.StdinPipe()
	stdout, _ := cmd.StdoutPipe()
	if err := cmd.Start(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	defer func() { stdin.Close(); cmd.Wait() }()
	var port int
	if _, err := fmt.Fscanf(bufio.NewReader(stdout), "PORT %d\n", &port); err != nil {
		fmt.Fprintln(os.Stderr, "server did not start:", err)
		os.Exit(1)
	}
	base := fmt.Sprintf("http://127.0.0.1:%d", port)

	tr := &http.Transport{}
	tr.Protocols = new(http.Protocols)
	tr.Protocols.SetUnencryptedHTTP2(true)
	client := &http.Client{Transport: tr}
	ctl := func(path string) []byte {
		resp, err := client.Get(base + path)
		if err != nil {
			fmt.Fprintln(os.Stderr, "control call failed:", err)
			os.Exit(1)
		}
		defer resp.Body.Close()
		b, _ := io.ReadAll(resp.Body)
		return b
	}
	for i := 0; i < 20; i++ { // open the connection before the clock starts
		ctl("/ctl/ping")
	}

	capacity := float64(*workers) / service.Seconds()
	rng := rand.New(rand.NewPCG(uint64(*repeat), 99))
	var (
		mu       sync.Mutex
		buckets  []bucket
		wg       sync.WaitGroup
		errCount atomic.Int64
		maxLag   time.Duration
	)
	ctl("/ctl/start")
	ctl("/ctl/phase?f=" + strconv.FormatFloat(phases[0].slow, 'f', -1, 64))
	start := time.Now()
	at := func(t time.Time) *bucket {
		i := int(t.Sub(start) / time.Second)
		for len(buckets) <= i {
			buckets = append(buckets, bucket{})
		}
		return &buckets[i]
	}

	oneRequest := func(arrived time.Time, n uint64) {
		defer wg.Done()
		jitter := rand.New(rand.NewPCG(uint64(*repeat), n)) // seeded, so retry timing is repeatable
		ref := arrived                                      // the first attempt's clock starts at the scheduled arrival
		attempts, rejected := 0, false
		for a := 0; a <= *retries; a++ {
			attempts++
			ctx, cancel := context.WithDeadline(context.Background(), ref.Add(*deadline))
			req, _ := http.NewRequestWithContext(ctx, http.MethodGet, base+"/work", nil)
			resp, err := client.Do(req)
			status := 0
			if err == nil {
				status = resp.StatusCode
				io.Copy(io.Discard, resp.Body)
				resp.Body.Close()
			} else if ctx.Err() == nil {
				errCount.Add(1) // a failure that was not the deadline: harness trouble
			}
			cancel()
			if status == http.StatusOK {
				lat := time.Since(arrived)
				mu.Lock()
				b := at(arrived)
				b.offered++
				b.good++
				b.attempts += attempts
				b.lat = append(b.lat, lat)
				mu.Unlock()
				return
			}
			rejected = status == http.StatusServiceUnavailable || status == http.StatusTooManyRequests
			if a < *retries {
				time.Sleep(time.Duration(float64(*backoff) * (1 + jitter.Float64())))
				ref = time.Now()
			}
		}
		mu.Lock()
		b := at(arrived)
		b.offered++
		b.attempts += attempts
		if rejected {
			b.rejected++
		} else {
			b.late++
		}
		mu.Unlock()
	}

	// Open-loop arrivals: requests are sent on a fixed random schedule
	// whether or not earlier ones have been answered.
	next, phaseEnd := start, start
	offeredByPhase := make([]int, len(phases))
	var sent uint64
	for pi, ph := range phases {
		phaseEnd = phaseEnd.Add(ph.dur)
		if pi > 0 {
			ctl("/ctl/phase?f=" + strconv.FormatFloat(ph.slow, 'f', -1, 64))
		}
		rate := ph.mult * capacity
		for {
			next = next.Add(time.Duration(rng.ExpFloat64() / rate * float64(time.Second)))
			if !next.Before(phaseEnd) {
				next = phaseEnd
				break
			}
			if d := time.Until(next); d > 0 {
				time.Sleep(d)
			}
			if lag := time.Since(next); lag > maxLag {
				maxLag = lag
			}
			offeredByPhase[pi]++
			sent++
			wg.Add(1)
			go oneRequest(next, sent)
		}
	}
	wg.Wait()

	var st stats
	if err := json.Unmarshal(ctl("/ctl/stats"), &st); err != nil {
		fmt.Fprintln(os.Stderr, "bad stats:", err)
		os.Exit(1)
	}
	// Reference line for requests answered in time: per phase, the smaller of
	// what arrived and what the service's capacity allows. Capacity uses the
	// service time the server measured in that phase, so timer overshoot on
	// this machine does not flatter or punish anyone. It is an estimate, not
	// a strict bound: work carried across a phase edge is ignored, so a run
	// can land a fraction of a percent above it.
	// Cancelled requests are included in the mean so that a service which
	// abandons long requests does not look faster than it is.
	mean := func(ps []phaseStat) (float64, int64) {
		var started, done, base, over int64
		for _, p := range ps {
			started += p.Started
			done += p.Completed
			base += p.BaseNS
			over += p.OverNS
		}
		if started == 0 || done == 0 {
			return service.Seconds(), 0
		}
		return (float64(base)/float64(started) + float64(over)/float64(done)) / 1e9, started
	}
	meanBase, _ := mean(st.Phases)
	bound := 0.0
	for pi, ph := range phases {
		m := meanBase
		if pi < len(st.Phases) {
			if pm, n := mean(st.Phases[pi : pi+1]); n >= 200 {
				m = pm
			}
		}
		bound += math.Min(float64(offeredByPhase[pi]), float64(*workers)/(m*ph.slow)*ph.dur.Seconds())
	}

	id := fmt.Sprintf("%s,%s,%d", *scenario, *guardName, *repeat)
	var tot bucket
	for i := range buckets {
		b := &buckets[i]
		fmt.Printf("T,%s,%d,%d,%d,%d,%d,%d,%.1f,%.1f\n", id, i,
			b.offered, b.good, b.rejected, b.late, b.attempts, pct(b.lat, 0.50), pct(b.lat, 0.99))
		tot.offered += b.offered
		tot.good += b.good
		tot.rejected += b.rejected
		tot.late += b.late
		tot.attempts += b.attempts
		tot.lat = append(tot.lat, b.lat...)
	}
	for _, sm := range st.Samples {
		fmt.Printf("L,%s,%d,%.2f,%d,%d\n", id, sm.MS, sm.Limit, sm.InGuard, sm.Waiting)
	}
	fmt.Printf("S,%s,%d,%d,%d,%d,%d,%.1f,%.1f,%.0f,%.3f,%.2f,%d\n", id,
		tot.offered, tot.good, tot.rejected, tot.late, tot.attempts,
		pct(tot.lat, 0.50), pct(tot.lat, 0.99), bound, meanBase*1e3,
		float64(maxLag)/float64(time.Millisecond), errCount.Load())
	fmt.Fprintf(os.Stderr, "%-10s %-16s #%d  in time %5.1f%%  (reference %5.1f%%)  rejected %5.1f%%  late %5.1f%%  errors %d\n",
		*scenario, *guardName, *repeat,
		100*float64(tot.good)/float64(tot.offered), 100*bound/float64(tot.offered),
		100*float64(tot.rejected)/float64(tot.offered), 100*float64(tot.late)/float64(tot.offered), errCount.Load())
}
