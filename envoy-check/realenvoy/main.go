// Upstream (64-worker FIFO service) and open-loop Poisson load generator, used
// to check Envoy's adaptive_concurrency filter end to end.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"math"
	"math/rand"
	"net/http"
	"os"
	"strconv"
	"sync"
	"time"
)

type arm struct {
	Name    string
	Port    int
	Sigma   float64
	Workers int // 0 means 64
}

func main() {
	var arms []arm
	b, _ := os.ReadFile("/w/arms.json")
	if err := json.Unmarshal(b, &arms); err != nil {
		panic(err)
	}
	for i := range arms {
		if arms[i].Workers == 0 {
			arms[i].Workers = 64
		}
	}
	if os.Args[1] == "serve" {
		for _, a := range arms {
			a := a
			sem := make(chan struct{}, a.Workers)
			h := func(w http.ResponseWriter, r *http.Request) {
				sem <- struct{}{}
				d := 80 * math.Exp(a.Sigma*rand.NormFloat64()-a.Sigma*a.Sigma/2)
				time.Sleep(time.Duration(d * float64(time.Millisecond)))
				<-sem
			}
			go http.ListenAndServe(fmt.Sprintf(":%d", a.Port+1000), http.HandlerFunc(h))
		}
		select {}
	}
	secs, _ := strconv.Atoi(os.Args[2])
	var wg sync.WaitGroup
	for i, a := range arms {
		wg.Add(1)
		go func(i int, a arm) {
			defer wg.Done()
			rate := .7 * float64(a.Workers) / .08 // 70% load, 80 ms mean
			c := &http.Client{Timeout: 10 * time.Second, Transport: &http.Transport{MaxIdleConnsPerHost: 2000}}
			r := rand.New(rand.NewSource(int64(i + 1)))
			var mu sync.Mutex
			ok, rej, other := 0, 0, 0
			per := map[int][2]int{}
			errs := map[string]int{}
			var lag time.Duration
			var in sync.WaitGroup
			start := time.Now()
			next := start
			for {
				next = next.Add(time.Duration(r.ExpFloat64() / rate * 1e9))
				if next.Sub(start) > time.Duration(secs)*time.Second {
					break
				}
				time.Sleep(time.Until(next))
				if l := time.Since(next); l > lag {
					lag = l
				}
				in.Add(1)
				at := next.Sub(start)
				go func() {
					defer in.Done()
					resp, err := c.Get(fmt.Sprintf("http://127.0.0.1:%d/", a.Port))
					code := 0
					if err == nil {
						io.Copy(io.Discard, resp.Body)
						resp.Body.Close()
						code = resp.StatusCode
					}
					if at < 30*time.Second {
						return
					}
					mu.Lock()
					defer mu.Unlock()
					p := per[int(at.Seconds())/30]
					p[1]++
					switch code {
					case 200:
						ok++
					case 503:
						rej++
						p[0]++
					default:
						other++
						m := fmt.Sprint(code)
						if err != nil {
							m = err.Error()
							if len(m) > 70 {
								m = m[len(m)-70:]
							}
						}
						if len(errs) < 8 {
							errs[m]++
						}
					}
					per[int(at.Seconds())/30] = p
				}()
			}
			in.Wait()
			mu.Lock()
			n := ok + rej + other
			s := ""
			for k := 1; k < secs/30; k++ {
				if p := per[k]; p[1] > 0 {
					s += fmt.Sprintf(" %.0f", 100*float64(p[0])/float64(p[1]))
				}
			}
			fmt.Printf("%-26s requests %d  503 %.2f%%  other %d  | %% per 30s:%s\n", a.Name, n, 100*float64(rej)/float64(n), other, s)
			fmt.Printf("   worst generator lag %v errors %v\n", lag, errs)
			mu.Unlock()
		}(i, a)
	}
	wg.Wait()
}
