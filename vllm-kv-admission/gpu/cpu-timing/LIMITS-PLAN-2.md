# Request limits again, with 24 instead of 25 and 26. Plan and predictions
Written 2026-12-29 03:04, after [RESULTS-LIMITS.md](RESULTS-LIMITS.md) and before any of these runs.

**Why.** The first test gave the request limit a handicap that we found only afterwards: on this processor a step gets slower each time the number of running requests passes a multiple of 8, and the limits 25 and 26 sit just behind such a jump. A fair test needs 24.

**Runs.** The same seven bursts, machines, model and settings, prefix caching on. Four settings in each job: default, `watermark=0.05`, `max_num_seqs=24`, `max_num_seqs=32`. Four repetitions: 28 jobs, 112 runs. 24 is the best limit for chat and for the equal burst by the clock with jumps, 32 for long answers. Both are tuned on the requests they are tested on; the watermark is not tuned.

| Burst | Gain by the clock with jumps: 5% | 24 | 32 |
|---|---|---|---|
| chat, mean of 3 | +3.7% | +2.9% | +1.9% |
| long, mean of 3 | +8.2% | +0.7% | +6.9% |
| equal | +7.3% | +8.7% | +8.1% |

| | Prediction | Probability |
|---|---|---|
| N1 | Chat: 24 and 5% are within 2 points of each other | 75% |
| N2 | Long answers: 5% is ahead of chat's limit (24) by at least 4 points | 90% |
| N3 | Long answers: 32 and 5% are within 2 points of each other | 80% |
| N4 | Equal: 24 is ahead of 5% by at least 0.5 points | 60% |
| N5 | Stops, steps and scheduled tokens equal the replay in all 112 runs | 95% |

**Consequences.** N1 and N3 hold: "a limit tuned to the traffic does about as well as 5%". N2 holds: "but the limit for one kind of traffic cost most of the gain on the other". N4 holds: for equal long answers the tuned limit is named first; if 5% is ahead or they are within 0.5 points, both are named as equals. N5 fails: nothing is judged before the cause is known.

**What this cannot show.** Sizes on a GPU, where the jumps may lie elsewhere or not exist. The equal burst is one set of requests.
