// paperserver repeats the closed-loop experiment of the paper on a real
// server: a Go net/http server on the loopback interface, the library's own
// HTTP middleware and DefaultLimiter around Gradient2Limit, and a separate
// client process that sends requests on an open-loop Poisson schedule.
//
// The library is v1.0.2 with pull request 274 applied (see setup.sh). The
// patch adds a constructor that reports the window mean; the default
// constructor, used for the minimum-fed runs, is unchanged.
//
//	paperserver run   -feed min|mean -dist ln0.5 -tol 1.0 -load 0.7 -seed 1 -dur 40m -warm 10m
//	paperserver serve ...   (started by run)
package main

import (
	"bufio"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"math"
	"math/rand/v2"
	"net"
	"net/http"
	"os"
	"os/exec"
	"sort"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/platinummonkey/go-concurrency-limits/core"
	gclhttp "github.com/platinummonkey/go-concurrency-limits/http"
	"github.com/platinummonkey/go-concurrency-limits/limit"
	"github.com/platinummonkey/go-concurrency-limits/limiter"
	"github.com/platinummonkey/go-concurrency-limits/strategy"
)

const (
	workers = 64
	mean    = 80 * time.Millisecond
)

// draw returns a service time as a multiple of the mean.
func draw(dist string, r *rand.Rand) float64 {
	if dist == "exp" {
		return r.ExpFloat64()
	}
	sigma, err := strconv.ParseFloat(strings.TrimPrefix(dist, "ln"), 64)
	if err != nil {
		panic("unknown distribution " + dist)
	}
	return math.Exp(r.NormFloat64()*sigma - sigma*sigma/2)
}

type serverStats struct {
	MeanLimit   float64 `json:"mean_limit"`
	Served      int64   `json:"served"`
	MeanDrawMS  float64 `json:"mean_draw_ms"`  // service time asked for
	MeanSleepMS float64 `json:"mean_sleep_ms"` // service time the timer delivered
}

func serve(args []string) {
	fs := flag.NewFlagSet("serve", flag.ExitOnError)
	feed := fs.String("feed", "min", "min or mean")
	dist := fs.String("dist", "ln0.5", "ln<sigma> or exp")
	tol := fs.Float64("tol", 1.0, "Gradient2 rtt tolerance")
	seed := fs.Uint64("seed", 1, "seed for service times")
	fs.Parse(args)

	// Same Gradient2 settings as the simulation: start 20, cap 200, floor 20,
	// queue size 4, smoothing 0.2, long window 600.
	g, err := limit.NewGradient2LimitWithRTTTolerance("g", 20, 200, 20, func(int) int { return 4 }, 0.2, 600, *tol,
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	if err != nil {
		panic(err)
	}
	// The library's default window: 1 s, at least 100 samples.
	build := limiter.NewDefaultLimiter
	if *feed == "mean" {
		build = limiter.NewDefaultLimiterWithAverageRTT
	}
	l, err := build(g, 1e9, 1e9, 1e5, 100, strategy.NewSimpleStrategy(g.EstimatedLimit()),
		limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	if err != nil {
		panic(err)
	}

	var (
		mu                  sync.Mutex
		rng                 = rand.New(rand.NewPCG(*seed, 4))
		pool                = make(chan struct{}, workers)
		measuring           atomic.Bool
		served              int64
		drawNS, sleepNS     int64
		limitSum, limitSamp float64
	)
	work := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		pool <- struct{}{} // wait for a worker; blocked senders are served first come, first served
		mu.Lock()
		d := time.Duration(draw(*dist, rng) * float64(mean))
		mu.Unlock()
		t := time.Now()
		time.Sleep(d)
		took := time.Since(t)
		<-pool
		if measuring.Load() {
			mu.Lock()
			served++
			drawNS += int64(d)
			sleepNS += int64(took)
			mu.Unlock()
		}
		w.WriteHeader(http.StatusOK)
	})
	go func() {
		for range time.Tick(100 * time.Millisecond) {
			if measuring.Load() {
				mu.Lock()
				limitSum += float64(l.EstimatedLimit())
				limitSamp++
				mu.Unlock()
			}
		}
	}()

	mux := http.NewServeMux()
	mux.Handle("/work", gclhttp.NewServerMiddleware(gclhttp.WithName("work"), gclhttp.WithLimiter(l))(work))
	mux.HandleFunc("/mark", func(w http.ResponseWriter, r *http.Request) { measuring.Store(true) })
	mux.HandleFunc("/stats", func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		json.NewEncoder(w).Encode(serverStats{
			MeanLimit: limitSum / limitSamp, Served: served,
			MeanDrawMS:  float64(drawNS) / float64(served) / 1e6,
			MeanSleepMS: float64(sleepNS) / float64(served) / 1e6,
		})
	})
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		panic(err)
	}
	fmt.Printf("PORT %d\n", ln.Addr().(*net.TCPAddr).Port)
	go http.Serve(ln, mux)
	io.Copy(io.Discard, os.Stdin) // exit when the client closes our stdin
}

func run(args []string) {
	fs := flag.NewFlagSet("run", flag.ExitOnError)
	feed := fs.String("feed", "min", "min or mean")
	dist := fs.String("dist", "ln0.5", "ln<sigma> or exp")
	tol := fs.Float64("tol", 1.0, "Gradient2 rtt tolerance")
	load := fs.Float64("load", 0.7, "offered load as a share of capacity")
	seed := fs.Uint64("seed", 1, "seed")
	dur := fs.Duration("dur", 40*time.Minute, "run length")
	warm := fs.Duration("warm", 10*time.Minute, "discarded at the start")
	fs.Parse(args)

	self, _ := os.Executable()
	cmd := exec.Command(self, "serve", "-feed", *feed, "-dist", *dist,
		"-tol", strconv.FormatFloat(*tol, 'f', -1, 64), "-seed", strconv.FormatUint(*seed, 10))
	cmd.Stderr = os.Stderr
	stdin, _ := cmd.StdinPipe()
	stdout, _ := cmd.StdoutPipe()
	if err := cmd.Start(); err != nil {
		panic(err)
	}
	defer func() { stdin.Close(); cmd.Wait() }()
	var port int
	if _, err := fmt.Fscanf(bufio.NewReader(stdout), "PORT %d\n", &port); err != nil {
		panic(err)
	}
	base := fmt.Sprintf("http://127.0.0.1:%d", port)
	client := &http.Client{Transport: &http.Transport{MaxIdleConns: 0, MaxIdleConnsPerHost: 4096}}
	get := func(path string) []byte {
		resp, err := client.Get(base + path)
		if err != nil {
			panic(err)
		}
		defer resp.Body.Close()
		b, _ := io.ReadAll(resp.Body)
		return b
	}

	var (
		mu                  sync.Mutex
		ok, rejected, other int
		lat                 []float64
		wg                  sync.WaitGroup
		maxLag              time.Duration
	)
	rps := *load * workers / mean.Seconds()
	rng := rand.New(rand.NewPCG(*seed, 99))
	start := time.Now()
	next, marked := start, false
	for {
		next = next.Add(time.Duration(rng.ExpFloat64() / rps * float64(time.Second)))
		if next.Sub(start) >= *dur {
			break
		}
		if d := time.Until(next); d > 0 {
			time.Sleep(d)
		}
		counted := next.Sub(start) >= *warm
		if counted && !marked {
			get("/mark")
			marked = true
		}
		if lag := time.Since(next); counted && lag > maxLag {
			maxLag = lag
		}
		wg.Add(1)
		go func(sched time.Time) {
			defer wg.Done()
			resp, err := client.Get(base + "/work")
			code := 0
			if err == nil {
				code = resp.StatusCode
				io.Copy(io.Discard, resp.Body)
				resp.Body.Close()
			}
			if !counted {
				return
			}
			mu.Lock()
			switch code {
			case http.StatusOK:
				ok++
				lat = append(lat, float64(time.Since(sched))/1e6)
			case http.StatusServiceUnavailable: // the middleware's default answer when the limit is reached
				rejected++
			default:
				other++
			}
			mu.Unlock()
		}(next)
	}
	wg.Wait()
	var st serverStats
	json.Unmarshal(get("/stats"), &st)
	sort.Float64s(lat)
	p := func(q float64) float64 {
		if len(lat) == 0 {
			return 0
		}
		return lat[int(q*float64(len(lat)-1))]
	}
	total := ok + rejected + other
	// dist,feed,tol,load,seed,requests,rejected%,mean limit,p50 ms,p99 ms,drawn ms,slept ms,max client lag ms,errors
	fmt.Printf("%s,%s,%.1f,%.2f,%d,%d,%.2f,%.1f,%.1f,%.1f,%.2f,%.2f,%.1f,%d\n",
		*dist, *feed, *tol, *load, *seed, total, 100*float64(rejected)/float64(total), st.MeanLimit,
		p(0.5), p(0.99), st.MeanDrawMS, st.MeanSleepMS, float64(maxLag)/1e6, other)
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: paperserver run|serve [flags]")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "serve":
		serve(os.Args[2:])
	case "run":
		run(os.Args[2:])
	}
}
