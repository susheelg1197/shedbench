# Reading the median instead of the 90th percentile: predictions
Written December 28, 2026, 19:10 (US Eastern), before any of these runs and before the results of [the independent rerun](../PREDICTIONS-independent.md) were read.

**Why.** In the first test on Microsoft's functions, 500 samples and higher limits were not enough on F7 and F8 although the server had room. The paper's calculation says why: with 500 samples the 90th percentile that Envoy reads there, even with its buffer of 25%, is 0.41 and 0.84 of the true one. The median is biased much less, because the calls still missing when a window closes are the slow ones. With 500 samples it reads 1.12 to 1.26 times the true median, buffer included, on all 16 services looked at, eight from each company ([calculated_reading.txt](calculated_reading.txt)).

**What runs.** Envoy 1.40.2, 64 workers, independent draws, 13 minutes at 70% load (the first 3 are not counted), then 5 minutes at 150%. x86 and ARM, one run each. `rec`: 90th percentile, 500 samples, both limits 51, as the paper recommends. `med`: the same with the median. `medlow`: the median and 500 samples, all else as in the documentation's example (50 and 25).

| | Prediction, on each machine | Confidence |
|---|---|---|
| M1 | `med` at 70%: at most 0.5% refused on all eight functions | 75% |
| M2 | `medlow` at 70%: at most 1% on all eight | 65% |
| M3 | `rec` at 70%: more than 0.5% on F7 and F8 | 62% |
| M4 | `med` at 150%: at least 88% useful work on all eight | 62% |
| M5 | `med` at 150%: useful work within 5 points of `rec` on at least 7 of 8 | 65% |
| M6 | no group is void (load generator more than 300 ms late) | 92% |

If M1 holds and M4 fails, the median trades false refusals for weaker protection, and the advice stays as it is with a warning.
