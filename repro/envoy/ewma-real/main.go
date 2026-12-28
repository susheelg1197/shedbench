// Copy of ../main.go with three additions: Mean, Slow, and the EWMA controller's baseline in scrape.
// Real Envoy under healthy load, overload and recovery, for several adaptive_concurrency settings.
// harness serve | load | scrape. Arms and their settings come from /w/arms.json.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"math/rand"
	"net/http"
	"os"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type arm struct {
	Name    string
	Port    int
	Sigma   float64
	Trace   string
	Workers int          // 0 means 64
	Ordered bool         // replay the trace in time order from a random start
	Phases  [][2]float64 // seconds, load as a fraction of capacity
	Steps   [][2]float64 // seconds after the first request, workers from then on (at most Workers)
	Mean    float64      // mean response time in ms, 0 means 80
	Slow    [2]float64   // seconds after the first request, factor on every response time from then on
}

func (a arm) mean() float64 {
	if a.Mean == 0 {
		return 80
	}
	return a.Mean
}

func (a arm) size() int {
	if a.Workers == 0 {
		return 64
	}
	return a.Workers
}

func main() {
	var arms []arm
	b, _ := os.ReadFile("/w/arms.json")
	if err := json.Unmarshal(b, &arms); err != nil {
		panic(err)
	}
	switch os.Args[1] {
	case "serve":
		serve(arms)
	case "scrape":
		scrape()
	case "load":
		var wg sync.WaitGroup
		for i, a := range arms {
			wg.Add(1)
			go func() { defer wg.Done(); load(i, a) }()
		}
		wg.Wait()
		r, err := http.Get("http://127.0.0.1:9901/stats?filter=rq_blocked")
		if err == nil {
			x, _ := io.ReadAll(r.Body)
			fmt.Print(string(x))
		}
	}
}

func serve(arms []arm) {
	var all map[string][]float64
	tb, _ := os.ReadFile("/w/trace_ordered.json") // same values as trace.json, in time order
	if err := json.Unmarshal(tb, &all); err != nil {
		panic(err)
	}
	for _, a := range arms {
		key, cut := strings.CutSuffix(a.Trace, "|nt") // nt: without the calls of 29 s and more
		emp, m := all[key], 0.0
		if cut {
			var keep []float64
			for _, x := range emp {
				if x < 29000 {
					keep = append(keep, x)
				}
			}
			emp = keep
		}
		for _, x := range emp {
			m += x / float64(len(emp))
		}
		if a.Trace != "" && m == 0 {
			panic("no trace " + a.Trace)
		}
		sem := make(chan struct{}, a.size())
		var once sync.Once
		var first time.Time
		var pos atomic.Int64
		if emp != nil {
			pos.Store(rand.Int63n(int64(len(emp))))
		}
		h := func(w http.ResponseWriter, r *http.Request) {
			once.Do(func() { first = time.Now(); go resize(sem, a) })
			select {
			case sem <- struct{}{}:
			case <-r.Context().Done(): // the caller gave up while queued
				return
			}
			d := a.mean() * math.Exp(a.Sigma*rand.NormFloat64()-a.Sigma*a.Sigma/2)
			if emp != nil {
				k := rand.Intn(len(emp))
				if a.Ordered {
					k = int(pos.Add(1)) % len(emp)
				}
				d = a.mean() * math.Max(emp[k]+rand.Float64()-.5, .05) / m
			}
			if a.Slow[1] > 0 && time.Since(first).Seconds() >= a.Slow[0] {
				d *= a.Slow[1]
			}
			time.Sleep(time.Duration(d * float64(time.Millisecond)))
			<-sem
		}
		go http.ListenAndServe(fmt.Sprintf(":%d", a.Port+1000), http.HandlerFunc(h))
	}
	select {}
}

// Workers are taken away by holding their places; running calls finish first.
func resize(sem chan struct{}, a arm) {
	start, held := time.Now(), 0
	for _, s := range a.Steps {
		time.Sleep(time.Until(start.Add(time.Duration(s[0] * 1e9))))
		for ; held < a.size()-int(s[1]); held++ {
			sem <- struct{}{}
		}
		for ; held > a.size()-int(s[1]); held-- {
			<-sem
		}
	}
}

// Every 0.2 s: blocked requests so far, whether a probe is active, limit, baseline.
func scrape() {
	t0 := time.Now()
	for range time.Tick(200 * time.Millisecond) {
		r, err := http.Get("http://127.0.0.1:9901/stats?filter=adaptive_concurrency")
		if err != nil {
			continue
		}
		v := map[string][4]string{}
		s := bufio.NewScanner(r.Body)
		for s.Scan() {
			k, x, _ := strings.Cut(s.Text(), ": ")
			p := strings.Split(k, ".")
			if len(p) < 3 {
				continue
			}
			q := v[p[1]]
			switch p[len(p)-1] {
			case "rq_blocked":
				q[0] = x
			case "min_rtt_calculation_active":
				q[1] = x
			case "concurrency_limit":
				q[2] = x
			case "min_rtt_msecs", "baseline_rtt_msecs":
				q[3] = x
			}
			v[p[1]] = q
		}
		r.Body.Close()
		for n, q := range v {
			fmt.Printf("%.1f %s %s\n", time.Since(t0).Seconds(), n, strings.Join(q[:], " "))
		}
	}
}

func load(i int, a arm) {
	c := &http.Client{Timeout: 10 * time.Second, Transport: &http.Transport{MaxIdleConnsPerHost: 4000}}
	r := rand.New(rand.NewSource(int64(i + 1)))
	np := len(a.Phases)
	ok, rej, other := make([]int, np), make([]int, np), make([]int, np)
	lat := make([][]float64, np)
	var mu sync.Mutex
	var in sync.WaitGroup
	var lag atomic.Int64
	start := time.Now()
	next, end := start, 0.0
	for p, ph := range a.Phases {
		begin := end
		end += ph[0]
		rate := ph[1] * float64(a.size()) / a.mean() * 1000
		for {
			next = next.Add(time.Duration(r.ExpFloat64() / rate * 1e9))
			at := next.Sub(start).Seconds()
			if at > end {
				next = start.Add(time.Duration(end * 1e9))
				break
			}
			time.Sleep(time.Until(next))
			sent := time.Now()
			lag.Store(max(lag.Load(), int64(sent.Sub(next))))
			in.Add(1)
			go func() {
				defer in.Done()
				resp, err := c.Get(fmt.Sprintf("http://127.0.0.1:%d/", a.Port))
				code := 0
				if err == nil {
					io.Copy(io.Discard, resp.Body)
					resp.Body.Close()
					code = resp.StatusCode
				}
				if at < begin+30 { // first 30 s of every phase dropped
					return
				}
				mu.Lock()
				defer mu.Unlock()
				switch code {
				case 200:
					ok[p]++
					lat[p] = append(lat[p], float64(time.Since(sent).Microseconds())/1000)
				case 503:
					rej[p]++
				default:
					other[p]++
				}
			}()
		}
	}
	in.Wait()
	for p, ph := range a.Phases {
		n := float64(ok[p] + rej[p] + other[p])
		sort.Float64s(lat[p])
		q := func(f float64) float64 {
			if len(lat[p]) == 0 {
				return 0
			}
			return lat[p][int(f*float64(len(lat[p])-1))]
		}
		fmt.Printf("%-30s load %.1f  503 %6.2f%%  timeouts %5.2f%%  served/capacity %5.1f%%  p50 %6.0f p99 %6.0f ms  n %.0f  lag %.0f ms\n", a.Name, ph[1],
			100*float64(rej[p])/n, 100*float64(other[p])/n, 100*ph[1]*float64(ok[p])/n, q(.5), q(.99), n, float64(lag.Load())/1e6)
	}
}
