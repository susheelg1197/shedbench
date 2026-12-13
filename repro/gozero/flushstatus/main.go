// Reproducer: with go-zero's default request timeout enabled, a handler that sets a
// non-200 status and then calls Flush sends 200 to the client.
// Run: go run ./flushstatus
package main

import (
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/http/httputil"
	"net/url"
	"time"

	"github.com/zeromicro/go-zero/core/conf"
	"github.com/zeromicro/go-zero/core/logx"
	"github.com/zeromicro/go-zero/rest"
)

func main() {
	logx.Disable()

	// A backend that answers 502 with a streamed (chunked) body, as an upstream in trouble does.
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusBadGateway)
		io.WriteString(w, "upstream failed\n")
		w.(http.Flusher).Flush()
	}))
	defer backend.Close()
	target, _ := url.Parse(backend.URL)
	proxy := httputil.NewSingleHostReverseProxy(target)

	// Load the config the way a real service does, so every default applies
	// (request timeout middleware on, 3000 ms).
	var c rest.RestConf
	if err := conf.LoadFromYamlBytes([]byte("Name: repro\nHost: 127.0.0.1\nPort: 18099\n"), &c); err != nil {
		panic(err)
	}
	srv := rest.MustNewServer(c)
	add := func(path string, h http.HandlerFunc, opts ...rest.RouteOption) {
		srv.AddRoute(rest.Route{Method: http.MethodGet, Path: path, Handler: h}, opts...)
	}
	flush404 := func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusNotFound)
		io.WriteString(w, "not found\n")
		w.(http.Flusher).Flush()
	}
	add("/noflush", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusNotFound)
		io.WriteString(w, "not found\n")
	})
	add("/flush", flush404)
	add("/flush-notimeout", flush404, rest.WithTimeout(-1))
	add("/proxy", proxy.ServeHTTP)
	go srv.Start()
	defer srv.Stop()
	time.Sleep(500 * time.Millisecond)

	for _, c := range []struct{ path string; want int }{
		{"/noflush", 404}, {"/flush-notimeout", 404}, {"/flush", 404}, {"/proxy", 502},
	} {
		resp, err := http.Get("http://127.0.0.1:18099" + c.path)
		if err != nil {
			fmt.Println(c.path, "error:", err)
			continue
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
		verdict := "ok"
		if resp.StatusCode != c.want {
			verdict = "WRONG"
		}
		fmt.Printf("%-17s handler sent %d, client received %d  %s\n", c.path, c.want, resp.StatusCode, verdict)
	}
}
