# Is a request limit as good as the watermark, with prefix caching on? Plan and predictions
Written 2026-12-29 01:48, before any of these runs.

**Why.** vLLM's guide suggests a lower request limit against preemptions, not the watermark. We have only modelled that comparison, and never timed equal long answers. Both are open points of our own review.

**Runs.** The six mixed bursts of PREDICTIONS.md (chat and long answers, 128 requests, sets 0 to 2) and one burst of 120 equal requests (400 prompt, 1,000 answer tokens). vLLM 0.36.0's CPU build, same machines, model and cache as before, prefix caching on. Four settings one after another in each job, four repetitions, each starting at another place of the cycle: 28 jobs, 112 runs.
- Mixed: default, `watermark=0.05`, `max_num_seqs=26`, `max_num_seqs=32`.
- Equal: default, `watermark=0.05`, `max_num_seqs=25`, `max_num_seqs=23` (as many as fit with their full answers, so it stands for a full reservation).

**How the limits were chosen.** `expect_limits.py` replayed every limit from 10 to 60 and took the best one per workload by modelled time: 26 on chat, 32 on long answers, 25 on equal. They are tuned on the very requests they are tested on, which favours them. The watermark was not tuned.

| Burst | Modelled gain over the default: 5% | 26 | 32 | 25 | 23 |
|---|---|---|---|---|---|
| chat, mean of 3 | +3.8% | +2.6% | +1.9% | | |
| long, mean of 3 | +8.5% | +3.9% | +7.3% | | |
| equal | +7.4% | | | +10.2% | +6.2% |

"Points" are differences between gains over the default of the same job.

| | Prediction | Probability |
|---|---|---|
| L1 | Long answers: 5% is ahead of chat's limit (26) by at least 2 points | 80% |
| L2 | Chat: 5% is ahead of the long answers' limit (32) by at least 0.5 points | 70% |
| L3 | The limit tuned for the workload and 5% are within 2 points of each other, on chat and on long answers | 75% |
| L4 | Equal: 5% gains at least 4% over the default | 80% |
| L5 | Equal: the best limit (25) is ahead of 5% by at least 1 point | 65% |
| L6 | Stops, steps and scheduled tokens equal the replay in all 112 runs | 90% |

**Consequences.** L1 and L2 hold: "a limit tuned on one kind of traffic does not travel" may be said as timed, with sizes. Either fails: that sentence goes back to "in our time model, caching off". L3 holds or a limit wins: our advice says that a tuned limit does about as well (or better). L5 holds: for equal long answers the advice names the limit first. L6 fails: nothing is judged before the cause is known.

**What this cannot show.** Sizes on a GPU. The equal burst is one set of requests, so its four repetitions show machine noise only. On this CPU an extra step costs little compared with a token, which helps low limits.
