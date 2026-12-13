// Open-loop load for the go-zero reproducer.
//
//	client -url http://localhost:18080 -slow 20 -fast 300,1300,300 -phase 15s
//
// Sends /slow at a constant rate and /fast at one rate per phase; prints, per phase and endpoint,
// how many requests were answered 200 and how many were shed (503).
package main

import (
	"flag"
	"fmt"
	"io"
	"math/rand/v2"
	"net/http"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type count struct{ ok, shed, other atomic.Int64 }

func main() {
	url := flag.String("url", "http://localhost:18080", "server")
	slow := flag.Float64("slow", 20, "/slow requests per second (0 for none)")
	fastStr := flag.String("fast", "300,1300,300", "/fast requests per second in each phase")
	phase := flag.Duration("phase", 15*time.Second, "phase length")
	flag.Parse()
	var fast []float64
	for _, s := range strings.Split(*fastStr, ",") {
		f, _ := strconv.ParseFloat(s, 64)
		fast = append(fast, f)
	}
	tr := &http.Transport{MaxIdleConns: 5000, MaxIdleConnsPerHost: 5000}
	cl := &http.Client{Transport: tr, Timeout: 5 * time.Second}
	counts := make([][2]count, len(fast))
	var cpuMax []int64 = make([]int64, len(fast))
	var wg sync.WaitGroup
	var cur atomic.Int64
	get := func(path string, idx int) {
		defer wg.Done()
		c := &counts[cur.Load()][idx]
		resp, err := cl.Get(*url + path)
		if err != nil {
			c.other.Add(1)
			return
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
		switch resp.StatusCode {
		case 200:
			c.ok.Add(1)
		case 503:
			c.shed.Add(1)
		default:
			c.other.Add(1)
		}
	}
	gen := func(path string, idx int, rate func() float64, stop <-chan struct{}) {
		r := rand.New(rand.NewPCG(uint64(idx), 1))
		next := time.Now()
		for {
			rt := rate()
			if rt <= 0 {
				select {
				case <-stop:
					return
				case <-time.After(50 * time.Millisecond):
					next = time.Now()
					continue
				}
			}
			next = next.Add(time.Duration(r.ExpFloat64() / rt * float64(time.Second)))
			if d := time.Until(next); d > 0 {
				select {
				case <-stop:
					return
				case <-time.After(d):
				}
			}
			wg.Add(1)
			go get(path, idx)
		}
	}
	stop := make(chan struct{})
	go gen("/slow", 0, func() float64 { return *slow }, stop)
	go gen("/fast", 1, func() float64 { return fast[cur.Load()] }, stop)
	go func() { // sample the CPU figure go-zero uses
		for {
			select {
			case <-stop:
				return
			case <-time.After(500 * time.Millisecond):
				if resp, err := cl.Get(*url + "/stat"); err == nil {
					b, _ := io.ReadAll(resp.Body)
					resp.Body.Close()
					if v, err := strconv.ParseInt(string(b), 10, 64); err == nil && v > cpuMax[cur.Load()] {
						cpuMax[cur.Load()] = v
					}
				}
			}
		}
	}()
	for i := range fast {
		cur.Store(int64(i))
		time.Sleep(*phase)
	}
	close(stop)
	wg.Wait()
	fmt.Printf("%-7s %-10s %-26s %-26s %s\n", "phase", "fast/s", "/slow ok / shed", "/fast ok / shed", "peak CPU (m)")
	for i := range fast {
		s, f := &counts[i][0], &counts[i][1]
		pct := func(c *count) string {
			t := c.ok.Load() + c.shed.Load() + c.other.Load()
			if t == 0 {
				return "-"
			}
			return fmt.Sprintf("%d / %d (%.0f%% shed)", c.ok.Load(), c.shed.Load(), 100*float64(c.shed.Load())/float64(t))
		}
		fmt.Printf("%-7d %-10.0f %-26s %-26s %d\n", i+1, fast[i], pct(s), pct(f), cpuMax[i])
	}
}
