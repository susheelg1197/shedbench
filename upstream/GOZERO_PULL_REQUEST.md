# Pull request for zeromicro/go-zero (merged as [#5938](https://github.com/zeromicro/go-zero/pull/5938))

Patch: [gozero-timeout-flush-status.patch](gozero-timeout-flush-status.patch)
Reproducer: [../repro/gozero/flushstatus/main.go](../repro/gozero/flushstatus/main.go)
Checked against: v1.11.0 and master at 58353ec.

## Title

fix(rest): keep the handler's status code when it flushes under TimeoutHandler

## Body

### What happens

With the timeout middleware on (the default), a handler that sets a status other than 200 and then
calls `Flush` answers the client with `200 OK`.

```go
func(w http.ResponseWriter, r *http.Request) {
    w.WriteHeader(http.StatusNotFound)
    io.WriteString(w, "not found\n")
    w.(http.Flusher).Flush()
}
```

| Route | Handler sent | Client received |
|---|---|---|
| no flush | 404 | 404 |
| flush, timeout off for the route (`rest.WithTimeout(-1)`) | 404 | 404 |
| flush, default timeout | 404 | **200** |
| `httputil.ReverseProxy` to an upstream that streams a 502 | 502 | **200** |

The access log still records 404 and 502, so the log and what the client saw disagree. The standard
library also prints `http: superfluous response.WriteHeader call` for each such request.

The trigger is narrow: a status other than 200 plus an explicit `Flush`. It shows up with
`httputil.ReverseProxy` routes whose upstream streams an error, and with streaming handlers that set
201, 206 or an error code before flushing. The `gateway` package is not affected (it does not flush).

### Why

`timeoutWriter.WriteHeader` only records the code. `timeoutWriter.Flush` then writes the buffered body
to the underlying `ResponseWriter` without sending that code first, so `net/http` sends an implicit 200.
When the handler returns, `ServeHTTP` calls `w.WriteHeader(tw.code)`, which is too late.

### The change

- `Flush` sends the recorded status code before the first body bytes, once.
- `ServeHTTP` does not call `WriteHeader` again after a flush, which also removes the
  `superfluous response.WriteHeader` warning.
- `Flush` now takes `tw.mu` and does nothing once the timeout response has been written. Without
  this, the new `WriteHeader` call in `Flush` could run after the 503 was sent. This is the same
  guard #5658 proposes; credit to @artisth for it. If #5658 is merged first I will rebase.
- A `WriteHeader` call after the first flush does not change the response (the header is already
  on the wire). It is not logged as superfluous.

No behaviour changes for handlers that do not flush, or that flush with status 200.
Out of scope: informational (1xx) codes are still treated as final by `timeoutWriter`, as before.

### Tests

- `TestTimeoutFlushKeepsStatusCode`: status then flush; status, flush, more body; flush with no
  explicit status; status set after the first flush.
- `TestTimeoutFlushKeepsStatusCodeOnRealServer`: a real `httptest.NewServer` and client, a direct
  handler and an `httputil.ReverseProxy` route.
- `TestTimeoutFlushAfterTimeout`: a flush after the timeout leaves the 503 response untouched.
- `TestTimeoutFlushRacesWithTimeout`: flushing while the timeout fires, run under `-race`.

The status-code tests fail on master. `go test -race ./rest/handler` and `go test ./rest/...` pass.

### Related

Earlier reports about `Flush` under the timeout handler: #3375, #3467 (headers and buffered body;
the status code was not covered). Open: #5658.

### Reproduce

```go
// go run ./flushstatus  (a go-zero server loaded from YAML defaults, four routes, one client)
```
Full program: see the reproducer linked above (60 lines, no dependencies beyond go-zero).

---

# Text prepared before filing (the fix was then merged as #5938 on December 15, 2026)

**Title:** rest: TimeoutHandler sends 200 when a handler sets another status and then calls Flush

**Body:** the "What happens" table and "Why" section above, the 60-line reproducer, go-zero v1.11.0,
Go 1.27, and the line "I have a fix with tests ready and can open a pull request."

Severity, stated plainly: a correctness bug with a narrow trigger. No crash and no security impact.
