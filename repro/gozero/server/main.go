// A go-zero REST service with default production settings (load shedding on, CPU threshold 900m).
//
//	/fast  burns about 2 ms of CPU
//	/slow  waits 1 s (a call to a slow dependency), uses almost no CPU
//	/stat  CPU usage as go-zero sees it
package main

import (
	"fmt"
	"net/http"
	"time"

	"github.com/zeromicro/go-zero/core/logx"
	"github.com/zeromicro/go-zero/core/stat"
	"github.com/zeromicro/go-zero/rest"
)

func burn(d time.Duration) {
	for t := time.Now(); time.Since(t) < d; {
	}
}

func main() {
	logx.Disable()
	var c rest.RestConf
	c.Name, c.Host, c.Port, c.Mode = "repro", "0.0.0.0", 8080, "pro"
	c.Timeout, c.CpuThreshold, c.MaxConns, c.MaxBytes = 3000, 900, 10000, 1 << 20
	c.Log.Mode, c.Log.Level = "console", "severe"
	c.Middlewares.Shedding, c.Middlewares.Timeout, c.Middlewares.Recover = true, true, true
	c.Middlewares.MaxConns = true
	s := rest.MustNewServer(c)
	defer s.Stop()
	s.AddRoutes([]rest.Route{
		{Method: http.MethodGet, Path: "/fast", Handler: func(w http.ResponseWriter, r *http.Request) {
			burn(2 * time.Millisecond)
			w.Write([]byte("ok"))
		}},
		{Method: http.MethodGet, Path: "/slow", Handler: func(w http.ResponseWriter, r *http.Request) {
			time.Sleep(time.Second)
			w.Write([]byte("ok"))
		}},
		{Method: http.MethodGet, Path: "/stat", Handler: func(w http.ResponseWriter, r *http.Request) {
			fmt.Fprintf(w, "%d", stat.CpuUsage())
		}},
	})
	s.Start()
}
