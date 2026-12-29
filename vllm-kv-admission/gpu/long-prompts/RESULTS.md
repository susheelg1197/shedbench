# Long prompts, few stops: no measurable change at 2%, a loss at 10%
Replay of the load in [llm-d router #5760](https://github.com/llm-d/llm-d-router/issues/5760) on vLLM's own scheduler, prefix caching on, with a **modelled** clock. No GPU was used. Plan and predictions: [PREDICTIONS.md](PREDICTIONS.md).

| Watermark | Preemptions per run | Output tokens/s against 0 (95% interval) | Slower in | 90th-percentile request time | Longest pause (P99) |
|---|---|---|---|---|---|
| 0 | 5.1 | | | 60.6 s | 3.6 s |
| 2% | 0.5 | +0.0% (-0.9 to +0.9) | 21 of 40 | +0.4% | 0.35 s |
| 5% | 0 | -1.7% (-2.6 to -0.9) | 28 of 40 | +2.1% | 0.31 s |
| 10% | 0 | **-3.6%** (-4.3 to -2.8) | 37 of 40 | +5.6% | 0.31 s |

**Against their GPUs.** ZeXi0308 measured -4.3, -3.8 and -5.3% at 10%, and 7 to 15% longer 90th-percentile times. The replay gives a similar, slightly smaller loss and a smaller change in request time.

**2% on their GPUs, Dec 29.** After these results were posted, ZeXi0308 [ran 0.02](https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8181705874) on the two RTX 4090s (vLLM 0.35.0, 1,039 requests, a related load with two shared 16k-token prompts): preemptions 33 to 0, output 437 to 435 tokens per second. That is the replay's answer for 2%: the stops go, throughput stays. The first token did not improve (within 5 s for 429 and 435 requests); holding requests in the router did that (908). [Pauses](https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8182340007) moved as in the replay: the P99 of each request's longest gap between tokens fell from 0.65 to 0.40 s (replay, on the earlier load: 3.6 to 0.35 s), the worst from 3.34 to 0.40 s, and requests with a gap above 1 s from 8 to 0.

**With a faster clock** (20 traces; first token, request time and preemptions are closer to theirs): 2% -0.4% (-1.2 to +0.4), 5% -1.2% (-2.2 to -0.2), 10% -3.1% (-4.4 to -1.8). Same order.

| Prediction | Result |
|---|---|
| V1: 10% changes throughput by -2 to -8% | held, -3.6% |
| V2: 1 to 8 preemptions per run at the default | held, 5.1 |
| P1: 2% loses less than half of what 10% loses | held |
| P2: 2% within 1% of the default on average | held |
| P3: 2% removes at least half of the preemptions | held, 90% |

**Limits.** Modelled time, checked against one outside data set at 0 and 10% only. Their traces are random and not published, so ours have the same description, not the same requests. The main clock is slower than their servers (271 against about 341 tokens per second), the check clock faster (374). Single traces vary a lot: at 2% the change ranged from -7.6 to +7.0%. The intervals cover the random traces, not errors in the clock, and a step does not get slower as contexts grow. The scheduler is the one of vLLM pull request #66680 (commit 9766401f), not the 0.34.0 they ran, and 2,048 prompt tokens per step is vLLM's default for such cards, not a published setting of theirs. **Routing is stickier than theirs:** the replay scores a session's earlier prompt as cached even after it was evicted, so 89 of 90 later turns went back to the same server, against 66 to 74 in their runs. A check on 12 traces that scores the real cache contents (81 of 90) gave -0.2% (±0.6) at 2% and -4.2% (±1.2) at 10%. The router's flow control and the delay of its metrics are left out. Six of the 40 traces were seen in a trial before the full run; without them 2% is +0.1% and 10% is -3.6%.

Files: replay.py, main.json, fast.json.
