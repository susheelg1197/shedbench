# Would a 2% watermark help with vLLM's other defaults left on? Plan and predictions
Written 2026-12-28 14:40, before any of these runs. 24 steady-overload jobs (STEADY-PLAN.md) are nearly done; none of their results has been read.

**Why.** A default has to help with prefix caching on, because that is how vLLM ships. With caching on only the 5% watermark was timed (known here: +3.8% on chat, +7.8% on long answers, RESULTS.md). 2% is the value a default would more likely take: it holds back less memory.

**Runs.** The six bursts of PREDICTIONS.md (chat and long answers, 128 requests, sets 0 to 2), same CPU machines, model and cache, prefix caching on in every run. In each job: default, 2%, the default again, 5%. The second default run shows the noise. Four repetitions, each starting at another place of the cycle: 24 jobs, 96 runs.

**What the scheduler does** (replay, `expect_default.py`), and the time by the clock in STEADY-PREDICTED.md:

| Set | Stops: default, 2%, 5% | Modelled gain, 2% | 5% |
|---|---|---|---|
| chat 0, 1, 2 | 17, 1, 0 / 48, 9, 1 / 30, 5, 0 | +2.6, +4.7, +3.5% | +2.7, +4.4, +4.3% |
| long 0, 1, 2 | 85, 19, 6 / 82, 20, 5 / 82, 25, 6 | +7.2, +7.2, +7.0% | +8.5, +8.8, +8.1% |

| | Prediction | Probability |
|---|---|---|
| M1 | 2% is faster than the default in at least 10 of 12 jobs on both workloads | 80% |
| M2 | Its mean gain is at least 2% on chat and 4% on long answers | 80% |
| M3 | 2% and 5% are within 2 points of each other on both workloads | 80% |
| M4 | Stops, steps and scheduled tokens equal the replay in all 96 runs | 90% |

Intervals use the three request sets as units, because repetitions of one set are not independent evidence about traffic.

**What this cannot show.** The size on a GPU, and harm: on this CPU an extra step costs little, so traffic that is rarely stopped, such as code completion, would look harmless here whatever happens on a GPU. The replay counts 0 to 13 more steps in five queues of 512 code-like requests at 2%.

**Consequences.** M1 or M2 fails: no default is proposed to vLLM on this evidence. M4 fails: nothing is judged before the cause is known. All hold: the proposal may name 2%, with these as CPU numbers, and still says that a GPU test with caching on and a GPU test of code-like traffic are open.

**Added 2026-12-28 14:44, while the jobs run and before any result was read, after an independent review.** The default's time in a job is the mean of its two runs. If only M3 fails, the proposal names both values with their numbers and does not call 2% enough. A run that differs from the replay is reported as M4 failed. No probability was changed.
