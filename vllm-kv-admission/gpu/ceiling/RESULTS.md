# What is the most any admission rule could gain, prefix caching on?

**Withdrawn as a limit on Dec 29, 2026.** The bound below assumes that a step costs a fixed part plus a part per token. The T4's recorded steps do not follow that line: a step with 40 running requests takes hardly longer than one with 25. A rule that runs very uneven batches is then not excluded by this argument. The same bound with the recorded times allows gains of about 90% on chat and 75% on long answers over a 5% watermark, which says nothing. The counts of steps and blocks below stay right; the percentages hold only for the straight-line clock.

Dec 28, 2026. Bursts of 128 requests, cache of 1,024 blocks of 32 tokens. **Nothing here is timed.** Seconds are modelled with the step costs of our T4 runs, raised as in the sensitivity check of the caching replay. Predictions written before each script: [PREDICTIONS.md](PREDICTIONS.md).

**The ceiling.** A running request must hold its cache, so the work has a volume: blocks times steps. No rule that keeps running requests' caches on the GPU can finish in fewer steps than volume divided by the pool, nor in fewer than the longest answer, nor compute fewer tokens than prompts plus answers. `ceiling.py` adds this up. The limit cannot always be reached, so the true room is smaller.

| Mean of three request sets | 5% watermark gained over the default | Any rule could gain over the 5% watermark, at most |
|---|---|---|
| Chat | 1.8% | **7.6%** (6.3 to 8.9) |
| Long answers | 2.8% | **14.1%** (8.4 to 17.7) |
| Code-like, bursts of 512, five sets | -0.1% | 2.5% (0.8 to 3.7) |

**Redone on Dec 29 with recorded step times: [STAIRS-ORDER.md](STAIRS-ORDER.md).** Longest first gains 12.3% on long answers and 2.9% on chat. The paragraph below is the older estimate.

**Where the rest is.** `order.py` replays the same bursts through vLLM's scheduler with the longest answers first. With the 5% watermark that gained 8.1% on long answers (3.6 to 12.4) and 2.8% on chat (1.8 to 3.8) over the order as sent. Shuffling the order ten times moved the time by 6 to 13% on long answers and 2 to 4% on chat, more than the watermark's own gain on long answers; the watermark still gained in all 60 shuffles.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| U1 | Chat: at most 10% left over the 5% watermark | 65% | held (7.6%) |
| U2 | Long answers: the same | 45% | **failed (14.1%)** |
| U3 | At least half of what is left comes from the end of the burst | 60% | not measured directly |
| U4 | Long answers: longest first gains 7% or more | 65% | held (8.1%) |
| U5 | Chat: longest first gains under 5% | 65% | held (2.8%) |

**Reading.** On chat and code-like bursts a cleverer rule for *when* to start a request has little left to win over a small watermark. On long answers more is left, and more than half of it is about *which* request starts first. That needs answer lengths, which a server does not know, and it makes short requests wait.

**Limits.** Bursts only. Under steady arrivals the order matters less and a queue may never empty. Rules that move a request's cache to CPU memory are outside this ceiling. One cache size and one set of step costs.
