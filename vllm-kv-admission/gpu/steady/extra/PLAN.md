# Five more chat repetitions at 1.4 of capacity: plan, written December 28, 2026, before any of them ran

**Why.** The first three repetitions are done. At 1.4 a 5% watermark served 16.3, 8.4 and 20.8% more tokens than the default; the 95% interval is -0.4 to +30.8%. By the rule fixed before those runs we do not call it faster. Three runs are too few to tell. These runs were decided after seeing that result, and the paper will say so.

**A flaw found while preparing this.** The chat windows of repetitions 2 and 3 (seeds 1 and 2) overlap in the trace: at 1.4 load 82 of the 267 requests of seed 2 also occur in seed 1, at 1.0 it is 16 of 201, at 0.85 none. So those two are not fully independent. The new windows overlap neither each other nor the old ones. `make_windows.py` uses the same rule as before and skips overlapping windows; it skipped seed 5.

**Runs.** Seeds 3, 4, 6, 7, 8; settings default, watermark 2% and 5%; load 1.4 only; everything else as before. 15 runs, a new engine for each, order of the settings rotated. About 55 minutes. Full reservation is left out to save time.

**Rules**
- The number of runs is fixed at five per setting. We do not stop early and do not add more.
- The five new repetitions decide alone. The interval over all eight is reported as well, marked as secondary.
- A setting is called faster if the 95% t-interval of the paired difference in tokens/s over the five lies above zero.
- A run that fails a check is repeated once by the notebook. If one is still missing, nothing is judged.
- If fewer than 15 runs finish because the session ends, they are completed later with the same script. Nothing is judged before that.

| | Prediction | Probability |
|---|---|---|
| X1 | 5% is faster than the default by the rule above | 90% |
| X2 | 2% is faster than the default by the rule above | 88% |
| X3 | 5% gains in each of the five runs | 85% |
| X4 | The mean gain of 5% is between 8 and 20% | 75% |
| X5 | 2% and 5% differ by at most 2 points on average | 80% |

**Consequences for the paper**
- X1 holds: "faster under overload on chat", with the size and interval from the five new runs first.
- X1 fails: the paper says that a gain was seen in the first runs and not confirmed, and the advice for chat rests on the bursts only.
- X5 fails: the advice names the better of the two values for this workload.
- Results are published whatever they are.
