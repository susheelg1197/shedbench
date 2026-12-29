# vLLM's asynchronous scheduling and the watermark: predictions
Written December 28, 2026, 21:18 (US Eastern), before the 36 sets ran.

**Why.** vLLM ships with asynchronous scheduling and prefix caching on. Nearly all our watermark tests had the first one off; one chat burst per setting had it on, with caching off. No test had both on.

**What runs.** vLLM's scheduler, no model: bursts of 128 requests, 32,768-token cache, the default, 2%, 5% and the reservation of vLLM #66680, caching off and on, one or two steps in flight. Chat: 36 separate stretches of the 2023 Azure trace. Long answers: 36 seeds. 1,152 replays. Time is modelled with the T4's step costs, the same for both kinds of scheduling, so it says what the scheduler's choices cost, not what asynchronous scheduling itself saves.

**Known before the start** ([check.json](check.json)). With one step in flight, 24 of 24 published runs came out equal. With two, the default on the chat burst timed on the T4 gives 14 stops and 13,418 repeated tokens (measured: 14 and 13,419). On these six bursts the stops moved by at most 3.

| | Prediction | Confidence |
|---|---|---|
| F1 | With caching on, asynchronous scheduling moves the mean gain of 2% by at most 0.3 points, both workloads | 88% |
| F2 | The same for 5% | 88% |
| F3 | With both defaults on, the 95% interval of the gain of 2% lies above zero, both workloads | 85% |
| F4 | With caching off, the order of the four settings is the same with both kinds of scheduling | 85% |

If F1 or F2 fails, every number we gave with asynchronous scheduling off gets that note. A timed test with both defaults on follows either way.
