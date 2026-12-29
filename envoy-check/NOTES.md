<!-- The first notes of December 2026, moved here from README.md on December 29, 2026, unchanged. Later results are linked in README.md. -->
# Envoy adaptive concurrency: baseline sampling check

Started Dec 15, 2026. Status: reproduced on real Envoy v1.40.2; sceptical review passed with limits; five repeats agree. Reported upstream as [envoy#50190](https://github.com/envoyproxy/envoy/issues/50190).

## Question
Does Envoy share the Paper 1 weakness (window minimum fed to a rule meant for the mean)?
**No.** `gradient_controller.cc` uses the same percentile for the baseline (minRTT) and the recent sample.

## Related weakness (hypothesis)
1. **Noise:** minRTT is one percentile of `request_count` (default 50) samples, then held for the whole interval.
   A low draw throttles a healthy service until the next measurement.
2. **Bias:** the probe ends at the first `request_count` *completions* of requests started after the probe began.
   With probe concurrency close to `request_count`, the slow requests are still in flight, so the baseline is
   biased low. Envoy's documented example uses min_concurrency 50 and request_count 50.

## Model results (70% load, 64 workers, 80 ms mean, 20 seeds x 20 min)
Steady-state rejects, excluding the probe window. With the true baseline every case is 0.00%.

| Latency | Docs example, count 50 | Docs example, count 500 | Defaults (p50, probe 3), count 50 |
|---|---|---|---|
| lognormal 0.25 | 0.00% | 0.00% | 0.00% |
| lognormal 0.5 | 2.72% | 0.00% | 0.00% |
| lognormal 1.0 | 11.47% | 0.07% | 1.24% |
| exponential | 9.33% | 0.00% | 2.37% |

Trade-off: at the default probe concurrency of 3, count 500 makes the probe itself reject about 17% of requests.
At probe concurrency 50 it costs about 0.1%.

Models: [defaultconfig](defaultconfig/main.go), [docsconfig](docsconfig/main.go). Real Envoy test: [realenvoy](realenvoy/main.go).

## Prior reports
Read: #14997, #18152, #47986, #47989, #49679 (long threads only in part). None of the text read describes the
completion bias. Open work nearby: an absolute buffer (#49679) and a probe-free EWMA controller (#47989, merged December 28, 2026).

## gRPC
Code and issue searches found no latency-based adaptive concurrency limiter in the grpc organisation. Not a target.

## Real Envoy v1.40.2
- First full run (9 arms) is INVALID: about 20% errors even with no limiter, spikes in every arm at once. Host overloaded.
  Kept as realenvoy/results-INVALID-overloaded.txt. Do not cite.
- Short clean run (3 arms, 150 s, first 30 s dropped, zero errors, worst generator lag 11.5 ms), lognormal 1.0, 70% load:
  docs example 17.02% rejected; same with request_count 500: 0.08%; no filter: 0.00%.
- 15-minute run (5 arms, about 504,000 requests each, zero errors, worst generator lag 139 ms), one repeat:

| Latency | Config | Rejected |
|---|---|---|
| lognormal 0.25 | docs example | 0.03% |
| lognormal 0.5 | docs example | 3.65% |
| lognormal 1.0 | docs example | 9.03% |
| lognormal 1.0 | docs example, request_count 500 | 0.14% |
| lognormal 1.0 | no filter | 0.00% |

## Cause: bias, not noise (model, [cohort](cohort/results.txt))
At lognormal 1.0 the docs-example baseline has a median of 0.54x the true p90. Using the first 50 requests *started*
instead of the first 50 *completed* gives 0.92x, and steady rejects fall from 11.47% to 0.79%.

## Review (Dec 15): stands, with limits
- No prior report found in Envoy issues/PRs or the web (search not exhaustive). #50182/#50183 cover a different problem.
- The docs example has been 50/50 only since #46602 (Aug 14, 2026). Before that the probe concurrency was 3.
- Size of the effect depends on the floor relative to normal concurrency: model gives 0.02% at 16 workers, 37.8% at 256.
- Maintainer position (#42243): the filter is for requests with similar expected cost. Sigma 1.0 is a wide spread.
- The cohort fix is NOT safe as modelled: one hung or cancelled request could pin the limit. Propose a docs change first.
- Count 500 reduces noise and bias together, so it does not isolate bias. Measured minRTT values are needed.
- Evidence value: an issue alone is negligible; a merged change is modest support, weak alone on major significance.

## Final real-Envoy data (Dec 15)
- Five repeats of the docs example at sigma 1.0, 15 min each, zero errors: 10.32, 10.73, 11.68, 12.09, 13.95% rejected
  (mean 11.75%). Measured minRTT is 0.52 to 0.55 of the true p90. Files: realenvoy/*-repeats-keep.*
- The earlier single run gave 9.03% and the 150 s run 17.02%; short runs vary a lot.
- Bias isolated with the same 50 samples: probe concurrency 50 gives 0.54, probe concurrency 3 gives 0.88 (sigma 1.0).
- Caveat: the logger merges back-to-back identical millisecond values, so medians are slightly approximate. All runs shared one laptop.
