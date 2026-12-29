# The bursts with prefix caching on, timed on the GPU. Plan and predictions
First version 2026-12-29 03:37 (commit 5cebaeb). **Changed 2026-12-29 03:52, before any GPU run with caching on**, after an independent check of the time model. What changed and why is at the end.

**Why bursts.** [../PLAN-GPU.md](../PLAN-GPU.md) times steady overload, where single runs differed by several points. The expected gain is only 1 to 4%, so three runs may not show it. In bursts, the same work timed twice with caching off gave gains within 0.7 points of each other. Both of those runs were in the same engine, so the difference between two engine starts is not known; the two passes here measure it.

**Runs.** The six bursts of 128 requests already timed with caching off (three chat, three long), same card, model, cache size and settings, prefix caching on. Default, 2% and 5%, each setting and workload in an engine of its own. Pass 1 (18 runs), then pass 2 in the reverse order, directly after it. About 90 minutes together. Script: gpu_bursts.py; judge: judge_bursts.py.

| Mean of three sets | 2% | 5% |
|---|---|---|
| Chat, recorded steps ([../STAIRS.md](../STAIRS.md)) | +1.1% | +0.1% |
| Chat, with a cost for cached context | +2.2 to +2.7% | +1.2 to +1.8% |
| Long answers, recorded steps | +2.5% | +1.7% |
| Long answers, with that cost | +2.6 to +4.2% | +2.0 to +3.9% |

| | Prediction | Probability |
|---|---|---|
| B1 | Chat: 5% changes the speed by between -0.5 and +2.5% on average | 75% |
| B2 | Long answers: 5% gains between 0.5 and 4.5% | 75% |
| B3 | Chat: 2% gains more than 5% | 70% |
| B4 | Chat: 2% gains more than 0 and at most 4% | 75% |
| B5 | Stops, steps and scheduled tokens equal the replay in every run | 90% |

**Consequences.** A gain counts only if the mean of the three sets is above 0 in both passes; "no gain" only if it is at or below 0 in both. If the passes disagree, or only one is complete, the answer is "undecided" and the article says so.
- 2% gains on chat and on long answers: the article gives these times in place of the modelled ones and names 2% as the first value to try.
- 2% does not gain on chat: the article says that a watermark is for long answers, and the proposal to change vLLM's default is dropped.
- B5 fails: nothing is judged before the cause is known.

**What changed.** (1) The recorded-step clock prices a resumed request by its new tokens only. With caching on it sits on blocks found again, and new tokens after a long context cost more. That makes the chat gains of the first version 1 to 2 points too low, so B1, B2 and B4 got wider or moved. Old ranges: B1 -1.5 to +1.5, B2 0.5 to 3.5, B4 up to 3. (2) Chat and long answers no longer share an engine start. (3) Pass 2 follows pass 1 directly, in case the session is cut. (4) "Undecided" is now a possible answer.

**Added 2026-12-29 04:34, during pass 1 (chat at the default and at 5% had been read).** The engine also records when every step started. [extract_steps.py](extract_steps.py) reduces those records, [check_steps.py](check_steps.py) compares the steps that carry prompt work on cached context with the three forms of the clock, which were fitted on caching-off runs. Those runs had only one such step with fewer than 1,024 new tokens on chat. Expected: on cached context the recorded time is between 0.85 and 1.25 of the expected one for at least one form on both workloads, 65%. If not, the modelled gains with caching on are withdrawn from the page, whatever the total times say.

**Added 2026-12-29 04:41, a second clock, made after all nine chat runs of pass 1 had been read and before any long-answer row was opened.** [held_clock.py](../held_clock.py) adds the cost of tokens held in memory (0.65 ms per 1,000 at a fixed number of requests). It is still fitted on caching-off bursts only. Because the chat results were known, its chat figures are a fit check, not a forecast. Its long-answer figures are a forecast (three sets, caching on, range over three forms):

| | Forecast |
|---|---|
| Default, seconds for sets 0, 1, 2 | 134 to 137, 107 to 110, 129 to 132 |
| Watermark 2%, mean gain | +2.9 to +4.7% |
| Watermark 5%, mean gain | +2.7 to +4.8% |

Expected: both mean gains over the two passes are between 1.5 and 6%, 65%; every default run is within 5% of its forecast, 60%. The predictions made earlier stay and are judged as written.

**Result of the step check, 2026-12-29 04:54 (15 of the 18 runs of pass 1): held.** On cached context the recorded time is 0.92 to 1.05 of the expected one for every form, on both workloads.

| Recorded / expected | Steps without cached context | Steps on cached context |
|---|---|---|
| Chat, first clock | 1.02 (442 steps) | 1.00 to 1.04 (104 steps) |
| Chat, with held context | 1.02 | 1.00 to 1.04 |
| Long answers, first clock | 1.03 to 1.04 (278 steps) | 0.94 to 1.05 (192 steps) |
| Long answers, with held context | 1.03 to 1.04 | 0.92 to 1.04 |

This machine is 2 to 4% slower than the one the clocks were fitted on, also where nothing is cached. Compared with that, the form "bends" with held context is closest on long answers; it is also the one with the smallest gains there. Weak spot: steps of up to 64 new tokens on chat took 20% longer than expected (9 steps). Files: [steps_pass1.txt](steps_pass1.txt), read off the notebook page by [steps_from_page.py](steps_from_page.py), rounded to 1 ms.
