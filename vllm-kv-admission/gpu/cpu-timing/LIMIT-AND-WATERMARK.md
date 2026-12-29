# A request limit and the watermark together. Plan and predictions
**Done, all four predictions held: [RESULTS-BOTH.md](RESULTS-BOTH.md).**

Written December 29, 2026, before any of these runs. One trial on a small made-up burst came first, only to see that the setup works.

**Why.** vLLM's recipe for MiniMax-M3.1-Flash sets both on its decode servers: `--max-num-seqs` tuned to the load and `--watermark 0.05` ([PUBLIC-SETTINGS.md](../../PUBLIC-SETTINGS.md)). So far we compared one against the other. A tuned limit did about as well as 5% ([RESULTS-LIMITS-2.md](RESULTS-LIMITS-2.md)), until the traffic changed. Is the watermark a safety net for a limit that is a little too high?

**Runs.** The six bursts of [PREDICTIONS.md](PREDICTIONS.md), prefix caching on, same machines, model and cache (32,768 tokens), an ordinary server. The limit is 8 above the best one we timed: 32 on chat (best 24), 40 on long answers (best 32). Each job: default, the limit, the limit with 5%, 5% alone. Four repetitions with rotated order: 24 jobs, 96 runs.

| | Stops: default, limit, both, 5% (three sets) | Gain by the clock with jumps: limit, both, 5% |
|---|---|---|
| Chat, limit 32 | 17, 5, 2, 0 / 48, 36, 2, 1 / 30, 13, 1, 0 | +1.9, +3.4, +3.7% |
| Long answers, limit 40 | 85, 45, 3, 6 / 82, 43, 1, 5 / 82, 47, 0, 6 | +3.8, +8.5, +8.2% |

| | Prediction | Probability |
|---|---|---|
| B1 | Adding 5% to the limit gains at least 1% on chat and 3% on long answers | 75% |
| B2 | Both together are within 1% of 5% alone on both workloads | 75% |
| B3 | Both together beat the limit alone in all six sets (means of four jobs) | 80% |
| B4 | Stops, steps and scheduled tokens equal the replay in all 96 runs | 95% |

**Consequences.** B1 and B2 hold: "with the watermark on, a limit that is somewhat too high does no harm". B1 fails: the watermark is not called a safety net. B4 fails: nothing is judged before the cause is known.

**What this cannot show.** Limits that are too low: there the watermark does nothing, because the memory never fills. Sizes on a GPU. Arrivals over time.
