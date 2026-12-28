# Code-like bursts: plan, written December 28, 2026, before any of them ran

**Why.** On long answers and on chat a small watermark helped when memory was short. Before anyone makes it a default, the opposite case matters: traffic that is rarely stopped, where holding back memory could only cost time. Code completion is such a case: long prompts, answers of about 28 tokens. We had counted steps for it, never seconds.

**Runs.** Five windows of 128 requests from Azure's 2023 code trace, all arriving at once; prompts up to 3,000 tokens; no two windows overlap (`make_windows.py`). Default, watermark 2% and 5%; same model, card and 32,768-token pool as before. Two rounds with the order reversed, one engine per setting and round: 30 runs, about 40 minutes.

**What the scheduler does, from the CPU** (`expect.py`): the default stops 1, 4, 0, 0, 0 requests; the watermarks stop none and add 0 to 2 steps. Modelled time against the default: -1.7 to +0.1%.

**Rules.** Time is the end of the burst, averaged over the two rounds. Interval: 95% t-interval over the five paired windows. "No harm" means that the whole interval lies below +2%. A run counts if all checks pass and nothing was cancelled; if one is missing, nothing is judged.

| | Prediction | Probability |
|---|---|---|
| K1 | 2% does no harm by this rule | 92% |
| K2 | 5% does no harm by this rule | 90% |
| K3 | The mean change of both is within 1.5% | 88% |
| K4 | The default stops at most 5 requests per window, the watermarks none | 97% |

**Consequences.** If K1 or K2 fails, the proposal for a default says so first, and that value is not proposed. If they hold, this shows no harm for bursts of 128 on one small model; it does not show it for longer queues, where the CPU counts up to 4% fewer tokens per step.
