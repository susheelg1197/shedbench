# Our branch in a real cluster (written Dec 29, 23:17, before any run)
kind on GitHub, branch a3a6bde95, one Gateway, a Fortio backend answering after 100 ms, 150 requests/s for 30 s per route (about 15 in flight, backend not overloaded).
| Route | Policy | Forecast |
|---|---|---|
| /plain | none | 0 refused |
| /default | adaptiveConcurrency: {} | 2 to 10% get 503 (first measurement: 3 at a time until 50 are done) |
| /tuned | minRTT requestCount 500, minConcurrency 50 | 0 refused |
| /capped | maxConcurrencyLimit 2, status 429 | 80 to 92% get 429, no 503 |
Also: the CRDs install, all policies are Accepted, Envoy accepts the listener (listener_update_rejected 0), min_rtt interval 60s is in the config dump.
