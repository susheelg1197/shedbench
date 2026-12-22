# Envoy PR 47989 (probe-free EWMA controller), tested Dec 17, 2026
**POSTED Dec 17, 02:58** with Susheel's yes: https://github.com/envoyproxy/envoy/pull/47989#issuecomment-7799289528. Simulation with a Go port of ewma_controller.cc; not run in Envoy, and the PR's own C++ was not compiled (the app's safety check refused that step).

**Finding:** the limit changes only in a window with at least 10 completed requests. The defaults start at 3 with 1 s windows, so at most about 3/latency requests finish per window. Above roughly 300 ms that can stay under 10, and then the limit never leaves 3.

64 workers, 70% load, 30 min, 19 services x 3 seeds (results_slow.txt):
| Mean response time | Still at limit 3 |
|---|---|
| 200-350 ms | 0 of 57 |
| 400 ms | 9 of 57 |
| 500 ms | 42 of 57 |
| 1 s | 54 of 57 |
| 2 s | 57 of 57 |

Stuck runs refuse about 93% at the end. With `initial_concurrency: 64`: 0 of 57 at 1 s and 2 s, also after a 5 min x4 slowdown (results_init.txt).
Good news: at 80 ms mean, 0.00% refused after 3 min on all 19 services, against 2.2-12.5% with Envoy Gateway's proposed probe defaults (measured in real Envoy, so not a like-for-like comparison).
Cold start with defaults, 80 ms mean: 90 s for 64 workers, 264 s for 256, 946 s for 1024 (results.txt).
Predictions: 8 of 9 in the first two sets held (7 failed: 54 of 57, not all); 10 held; 11 failed (no run got stuck).
Earlier reports: none found in the PR's comments and reviews. The 10-completion rule was added Nov 30.

## Comment as posted
I simulated this controller with a Go port of `ewma_controller.cc` (not Envoy itself), and with the defaults the limit can stay at 3 for good. It only changes in a window with at least 10 completions, but 3 requests in flight finish only about 3/latency per second. On a healthy backend with 64 workers at 70% load, using response times from a public Alibaba trace scaled to a 1 s mean, 54 of 57 runs were still at 3 after 30 minutes, refusing about 93% of requests. At 500 ms it was 42 of 57, and at 350 ms or less none.

With `initial_concurrency: 64` it never happened. Would it make sense to let the limit use samples pooled across windows, as the baseline does, or to note in the docs that slow backends need a higher `initial_concurrency`?
