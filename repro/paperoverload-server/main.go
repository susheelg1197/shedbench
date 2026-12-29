// overloadserver runs the overload of ../paperoverload on a real server: the
// net/http server, library middleware and separate client process of
// ../paperserver, with 5 minutes at 70% load, 20 minutes at 150% and
// 5 minutes at 70% again. Needs ../paperserver/gcl (../paperserver/setup.sh).
//
//	overloadserver run -feed min|mean -dist ln0.5 -tol 1.0 -cap 200 -seed 1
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

// Phases, in seconds after the start. The overload lasts from 300 to 1500.
var (
	edges = []float64{120, 300, 330, 420, 900, 1500, 1620, 1800}
	names = []string{"before", "0-30 s", "30 s-2 min", "2-10 min", "10-20 min", "after 0-2 min", "after 2-5 min"}
)

func phase(s float64) int {
	for i := len(names) - 1; i >= 0; i-- {
		if s >= edges[i] {
			return i
		}
	}
	return -1
}

// serverStats holds, per phase, the mean limit and the share of busy workers, sampled every 10 ms.
type serverStats struct {
	Limit, Work []float64
	Minutes     []float64 // mean limit in each minute since the server started
}

func serve(args []string) {
	fs := flag.NewFlagSet("serve", flag.ExitOnError)
	feed := fs.String("feed", "min", "min or mean")
	dist := fs.String("dist", "ln0.5", "ln<sigma> or exp")
	tol := fs.Float64("tol", 1.0, "Gradient2 rtt tolerance")
	seed := fs.Uint64("seed", 1, "seed for service times")
	limCap := fs.Int("cap", 200, "largest limit")
	allowance := fs.Int("q", 4, "queue allowance")
	long := fs.Int("long", 600, "long window, in updates")
	fs.Parse(args)

	// Same Gradient2 settings as the simulation: start 20, floor 20,
	// queue size 4, smoothing 0.2, long window 600.
	g, err := limit.NewGradient2LimitWithRTTTolerance("g", 20, *limCap, 20, func(int) int { return *allowance }, 0.2, *long, *tol,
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
		mu          sync.Mutex
		rng         = rand.New(rand.NewPCG(*seed, 4))
		pool        = make(chan struct{}, workers)
		cur         atomic.Int64 // phase set by the client, -1 before the first
		lim, wrk, n = make([]float64, len(names)), make([]float64, len(names)), make([]float64, len(names))
		minutes     []float64
	)
	work := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		pool <- struct{}{} // wait for a worker; blocked senders are served first come, first served
		mu.Lock()
		d := time.Duration(draw(*dist, rng) * float64(mean))
		mu.Unlock()
		time.Sleep(d)
		<-pool
		w.WriteHeader(http.StatusOK)
	})
	cur.Store(-1)
	go func() {
		begin, sum, k := time.Now(), 0.0, 0.0
		for range time.Tick(10 * time.Millisecond) {
			if time.Since(begin) >= time.Duration(len(minutes)+1)*time.Minute {
				mu.Lock()
				minutes = append(minutes, sum/k)
				mu.Unlock()
				sum, k = 0, 0
			}
			sum, k = sum+float64(l.EstimatedLimit()), k+1
			if p := cur.Load(); p >= 0 {
				mu.Lock()
				lim[p] += float64(l.EstimatedLimit())
				wrk[p] += 100 * float64(len(pool)) / workers
				n[p]++
				mu.Unlock()
			}
		}
	}()

	mux := http.NewServeMux()
	mux.Handle("/work", gclhttp.NewServerMiddleware(gclhttp.WithName("work"), gclhttp.WithLimiter(l))(work))
	mux.HandleFunc("/mark", func(w http.ResponseWriter, r *http.Request) {
		p, _ := strconv.Atoi(r.URL.Query().Get("p"))
		cur.Store(int64(p))
	})
	mux.HandleFunc("/stats", func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		s := serverStats{make([]float64, len(names)), make([]float64, len(names)), minutes}
		for i := range names {
			s.Limit[i], s.Work[i] = lim[i]/n[i], wrk[i]/n[i]
		}
		json.NewEncoder(w).Encode(s)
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
	limCap := fs.Int("cap", 200, "largest limit")
	allowance := fs.Int("q", 4, "queue allowance")
	long := fs.Int("long", 600, "long window, in updates")
	scale := fs.Float64("scale", 1, "shortens the schedule, for a trial")
	seed := fs.Uint64("seed", 1, "seed")
	perMinute := fs.Bool("minutes", false, "print the limit minute by minute instead of the phases")
	fs.Parse(args)
	for i := range edges {
		edges[i] *= *scale
	}

	self, _ := os.Executable()
	cmd := exec.Command(self, "serve", "-feed", *feed, "-dist", *dist,
		"-tol", strconv.FormatFloat(*tol, 'f', -1, 64), "-seed", strconv.FormatUint(*seed, 10), "-cap", strconv.Itoa(*limCap),
		"-q", strconv.Itoa(*allowance), "-long", strconv.Itoa(*long))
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

	type counts struct {
		ok, rejected, other int
		lat                 []float64
		lag                 time.Duration
	}
	var (
		mu sync.Mutex
		ph = make([]counts, len(names))
		wg sync.WaitGroup
	)
	rng := rand.New(rand.NewPCG(*seed, 99))
	begin := time.Now()
	next, last := begin, -1
	for {
		load, s := 0.7, next.Sub(begin).Seconds()
		if s >= edges[1] && s < edges[5] {
			load = 1.5
		}
		next = next.Add(time.Duration(rng.ExpFloat64() / (load * workers / mean.Seconds()) * float64(time.Second)))
		s = next.Sub(begin).Seconds()
		if s >= edges[len(edges)-1] {
			break
		}
		if d := time.Until(next); d > 0 {
			time.Sleep(d)
		}
		p := phase(s)
		if p != last {
			go get("/mark?p=" + strconv.Itoa(p))
			last = p
		}
		if lag := time.Since(next); p >= 0 {
			mu.Lock()
			ph[p].lag = max(ph[p].lag, lag)
			mu.Unlock()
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
			if p < 0 {
				return
			}
			took := float64(time.Since(sched)) / 1e6
			mu.Lock()
			defer mu.Unlock()
			switch code {
			case http.StatusOK:
				ph[p].ok++
				ph[p].lat = append(ph[p].lat, took)
			case http.StatusServiceUnavailable: // the middleware's answer when the limit is reached
				ph[p].rejected++
			default:
				ph[p].other++
			}
		}(next)
	}
	wg.Wait()
	var st serverStats
	json.Unmarshal(get("/stats"), &st)
	if *perMinute {
		errs, lag := 0, time.Duration(0)
		for _, c := range ph {
			errs, lag = errs+c.other, max(lag, c.lag)
		}
		fmt.Printf("%s,%s,%.1f,%d,%d,%d,%d,%.1f,%d", *dist, *feed, *tol, *limCap, *allowance, *long, *seed, float64(lag)/1e6, errs)
		for _, m := range st.Minutes {
			fmt.Printf(",%.1f", m)
		}
		fmt.Println()
		return
	}
	// dist,feed,tol,cap,seed,phase,requests,rejected%,work%,limit,p50 ms,p99 ms,max client lag ms,errors
	for i, c := range ph {
		sort.Float64s(c.lat)
		q := func(f float64) float64 { return c.lat[int(f*float64(len(c.lat)-1))] }
		total := c.ok + c.rejected + c.other
		fmt.Printf("%s,%s,%.1f,%d,%d,%s,%d,%.2f,%.1f,%.1f,%.1f,%.1f,%.1f,%d\n", *dist, *feed, *tol, *limCap, *seed, names[i], total,
			100*float64(c.rejected)/float64(total), st.Work[i], st.Limit[i], q(.5), q(.99), float64(c.lag)/1e6, c.other)
	}
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: overloadserver run|serve [flags]")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "serve":
		serve(os.Args[2:])
	case "run":
		run(os.Args[2:])
	}
}
