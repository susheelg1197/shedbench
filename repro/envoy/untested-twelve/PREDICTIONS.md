# Envoy's defaults on the twelve services the paper did not try: predictions
Written December 28, 2026, 19:22 (US Eastern), before any of these runs.

**Why.** The paper calculates what the defaults (3 requests at a time during a measurement, 50 samples, the median) lose at 70% load, and says that measurement and calculation agree. That was checked on seven of its 19 Alibaba services. The calculation counts only the requests refused while Envoy measures. It leaves out a second loss: if the baseline comes out too low even with Envoy's buffer of 25%, the limit stays low between measurements as well.

In the independent rerun on [Microsoft's functions](../second-trace/PREDICTIONS-independent.md), of which 24 of 40 settings per machine had been read when this was written, one function (F5) lost 9.0% against 2.5% calculated. It is the function whose median baseline, buffer included, is the smallest share of the true median: 0.77. This explanation came after seeing the result, so it needs a test on data where it was not seen.

[calculated.txt](calculated.txt) gives the share for all 19 Alibaba services. The seven in the paper are all at 1.04 or more. Among the other twelve, two are at 0.77 (T01 and T10) and ten at 1.10 or more.

**What runs.** Envoy 1.40.2, 64 workers, 70% load, 15.5 minutes, calls in recorded order as in the paper, x86 and ARM, one run each. `gw`: the defaults. `gwFM`: the same with the minimum limit and the probe limit at 51.

| | Prediction, on each machine | Confidence |
|---|---|---|
| T1 | `gw` on T01 and T10: each refuses at least 1.3 times the calculated value | 77% |
| T2 | `gw` on the other ten: each within 25% of the calculated value | 72% |
| T3 | `gwFM`: at most 0.5% refused on all twelve | 85% |
| T4 | no group is void (load generator more than 300 ms late) | 92% |

If T1 fails, the explanation is wrong or incomplete, and F5's loss stays unexplained. If T1 and T2 hold, the paper's statement about the defaults has to be limited to services with a share above 1.
