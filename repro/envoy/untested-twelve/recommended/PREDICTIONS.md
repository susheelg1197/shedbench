# The paper's settings on the twelve services: predictions
Written December 28, 2026, 19:56 (US Eastern), before any of these runs.

**Why.** The paper recommends 500 samples and a minimum limit and probe limit of 51 for 64 workers, read at the 90th percentile. That was tried on eight of its 19 services (T00, T01 and T08 among the twelve here). On two of eight [Microsoft functions](../../second-trace/RESULTS.md) it still refused 1 to 2.5%, and [reading the median](../../second-trace/median/RESULTS.md) cured those two but harmed a third, whose response times rise steeply right at the median. A rule for choosing the percentile was written after seeing those results. This is its first test on other services.

**What runs.** Envoy 1.40.2, 64 workers, calls in recorded order, 13 minutes at 70% load (the first 3 are not counted), then 5 minutes at 150%. x86 and ARM, one run each. `rec`: the paper's settings. `med`: the same with the median.

[calculated.txt](calculated.txt): with 500 samples every baseline, buffer included, is above the true value for both percentiles, 1.16 to 1.26 times. None of the twelve has the very long calls of F7 and F8. Only T01 rises steeply at the median (55th percentile 1.22 times the median, 60th 1.44; the others at most 1.06 and 1.12).

| | Prediction, on each machine | Confidence |
|---|---|---|
| R1 | `rec` at 70%: at most 0.5% refused on all twelve | 90% |
| R2 | `med` at 70%: at most 0.5% on the eleven other than T01 | 80% |
| R3 | T01 at 70%: `med` refuses more than `rec` | 68% |
| R4 | `rec` at 150%: at least 90% useful work on all twelve | 65% |
| R5 | T01 at 150%: useful work with `med` at least 3 points below `rec` | 58% |
| R6 | no group is void (load generator more than 300 ms late) | 92% |

If R1 fails, the paper's advice fails on its own data. If R3 and R5 fail, the rule about the median is not supported by these services.
