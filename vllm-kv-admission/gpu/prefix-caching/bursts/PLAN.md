# The bursts with prefix caching on, timed on the GPU. Plan and predictions
Written 2026-12-29 03:37, before any GPU run with caching on.

**Why bursts.** [../PLAN-GPU.md](../PLAN-GPU.md) times steady overload, where single runs differed by several points. By [../STAIRS.md](../STAIRS.md) the gain is only 0 to 4%, so three runs may not show it. In bursts, the same work timed twice with caching off gave gains within 0.7 points of each other.

**Runs.** The six bursts of 128 requests already timed with caching off (three chat, three long), same card, model, cache size and settings, prefix caching on. Default, 2% and 5%. Pass 1 (18 runs, about 36 minutes) in the order default, 5%, 2%; pass 2 in the reverse order, later in the session. Script: gpu_bursts.py; judge: judge_bursts.py.

| Mean of three sets, by the recorded steps | 2% | 5% |
|---|---|---|
| Chat | +1.1% | +0.1% |
| Long answers | +2.5% | +1.7% |

| | Prediction | Probability |
|---|---|---|
| B1 | Chat: 5% changes the speed by between -1.5 and +1.5% on average | 75% |
| B2 | Long answers: 5% gains between 0.5 and 3.5% | 75% |
| B3 | Chat: 2% gains more than 5% | 75% |
| B4 | Chat: 2% gains more than 0 and at most 3% | 75% |
| B5 | Stops, steps and scheduled tokens equal the replay in every run | 90% |

**Consequences.** B1, B2 and B4 hold: the article gives these times in place of the modelled ones and names 2% as the first value to try. 2% does not gain on chat (mean at or below 0): the article says that a watermark is for long answers, and the proposal to change vLLM's default is dropped. A gain above the range: the recorded-step clock is wrong and STAIRS.md says so. B5 fails: nothing is judged before the cause is known. If only one pass is complete, it is judged alone and that is said.
