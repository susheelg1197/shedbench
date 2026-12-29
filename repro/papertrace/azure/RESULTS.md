# The window minimum on a second trace: results

Two of five predictions failed ([PREDICTIONS.md](PREDICTIONS.md), written first). Rejected requests, %, mean of ten seeds, 70% load; `output.txt` has the ranges and the other loads.

| Function | spread of the window minimum | of the window mean | min | mean | min, tolerance 1.5 | mean, 1.5 | min, lowest 0.1% removed | min, in order | mean, in order |
|---|---|---|---|---|---|---|---|---|---|
| 653cdb | 1.078 | 0.071 | 56.6 | 0.0 | 56.6 | 0.0 | 56.9 | 56.9 | 0.0 |
| 556ccf | 0.770 | 0.034 | 56.3 | 0.0 | 54.3 | 0.0 | 55.4 | 49.4 | 54.2 |
| 30aa43 | 0.419 | 0.229 | 51.9 | 2.8 | 17.6 | 0.0 | 0.5 | 59.6 | 53.6 |
| 9b61fd | 0.176 | 0.053 | 0.2 | 0.0 | 0.0 | 0.0 | 0.0 | 10.9 | 8.9 |
| 7b0f28 | 0.149 | 0.092 | 0.2 | 0.0 | 0.0 | 0.0 | 0.2 | 0.3 | 0.5 |
| 6b2db9 | 0.049 | 0.193 | 0.0 | 0.2 | 0.0 | 0.0 | 0.0 | 0.3 | 47.1 |
| 8e5f53 | 0.031 | 0.128 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.3 | 2.5 |
| 34f477 | 0.024 | 0.229 | 0.0 | 2.3 | 0.0 | 0.0 | 0.0 | 0.5 | 0.3 |
| 313c03 | 0.018 | 0.130 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2.9 | 17.5 |
| cc5bb2 | 0.004 | 0.262 | 0.0 | 7.4 | 0.0 | 0.0 | 0.0 | 10.4 | 27.4 |

| | Prediction | Outcome |
|---|---|---|
| T1 | the minimum rejects on exactly the four functions at 0.17 or above | **failed**: also on 7b0f28, just below at 0.149, with 0.2% |
| T2 | at most one function on the wrong side | held, 9 of 10 |
| T3 | the mean rejects on at least two of the four functions with the most uneven window mean | held, on all four (0.2 to 7.4%) |
| T4 | the mean with tolerance 1.5 rejects on none | held |
| T5 | without the readings below the 0.1st percentile, the minimum rejects on none | **failed**: 556ccf and 653cdb still lose 55 and 57%, 30aa43 0.5%, 7b0f28 0.2% |

**What it means.** The spread of the window minimum sorted the functions well on data it had not seen, and the size of the loss follows it: the three functions above 0.4 lose more than half of their requests, those near 0.15 to 0.18 a fraction of a percent. On Alibaba's trace, removing the fastest 0.1% of the readings ended every rejection. That does not carry over: on two functions here, the whole lower end is spread out, not just a few readings.

**Not predicted.** Replayed in recorded order, the mean-fed limiter rejects on nine of the ten functions, up to 54%. The replay squeezes two weeks into minutes, so slow changes of a function become sudden ones and some of these rejections may answer a real overload.

**Added December 29, 2026** ([slowest.txt](slowest.txt), `SLOWEST=1`):
- The rejections by the mean-fed limiter with independent draws come from a few very slow calls. Without the slowest 0.5% of calls it rejects nothing on any of the ten functions; without the slowest 0.1%, still 0.5% on 30aa43 and 2.8% on cc5bb2.
- In recorded order a tolerance of 1.5 does not end them: 52.0% on 556ccf, 46.6% on 30aa43, 12.3% on cc5bb2, 2.8% on 313c03 and 0.2% on 8e5f53, nothing on the other five.
- Of the eight functions checked, the replay overloads the server for part of the time on five. On the other three it never does, and there the mean-fed limiter still rejects 8.9% (9b61fd), 47.1% (6b2db9) and 0.5% (7b0f28) at tolerance 1, and nothing at 1.5.

**Limits.** Simulation of one algorithm; ten functions of one more company; durations in whole milliseconds, scaled to a mean of 80 ms, some of them from functions that run for minutes. To run it: `../../envoy/second-trace/select_azure.py` writes `all_passing.csv`; then `TRACE_CSV=<that file> go run ./repro/papertrace` in the repository's root (4 minutes).
