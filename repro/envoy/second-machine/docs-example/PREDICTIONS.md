# The documentation example with one number changed: predictions
Written December 28, 2026, 17:57 (US Eastern), before any of these runs.

**What runs.** The example of Envoy's documentation as it is (50 samples) and with only `request_count` raised to 500, as proposed in [envoyproxy/envoy#50442](https://github.com/envoyproxy/envoy/pull/50442); everything else stays: `min_concurrency` 50, minimum limit 25, p90. Eight services of the public Alibaba trace, 70% load, 15.5 minutes, 64 workers, Envoy 1.40.2, on GitHub's 4-core x86 and ARM machines, one run each. On the Mac three of the eight were measured at 70% load, twice each: 0.09 to 0.25% refused with 500 samples, 3.6 to 15.4% with 50.

| | Prediction, on each machine | Confidence |
|---|---|---|
| D1 | 500 samples: at most 0.5% refused for every service | 85% |
| D2 | 50 samples: between 2.7 and 5.5% refused on average | 80% |
| D3 | On average 500 samples refuse less than a tenth of what 50 refuse | 88% |
| D4 | No group is void (load generator more than 300 ms late) | 92% |

Not covered: 90% load, where 500 samples alone did not help one service with rare, very slow calls (12.8 and 14.5% on C), as the proposal says.
