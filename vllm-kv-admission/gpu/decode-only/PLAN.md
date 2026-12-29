# A server that only writes answers: does the watermark help more there? Plan and predictions
**Done, all five predictions held: [RESULTS.md](RESULTS.md).** The GPU test below has not run yet.

Written December 29, 2026, before any of these runs. One trial on a small made-up burst (24 requests) came first, to see that the setup works. Its stops, steps and scheduled tokens equalled the replay in all four runs; 12 stops became 9, and the watermark runs were 1.8% (caching off) and 3.4% (on) faster. It is not part of the test.

**Why.** Large deployments split the work: prefill servers read the prompts, decode servers write the answers. vLLM's recipe for MiniMax-M3.1-Flash sets a 5% watermark on the decode servers and gives no number for it ([PUBLIC-SETTINGS.md](../../PUBLIC-SETTINGS.md)). In [vLLM issue #64460](https://github.com/vllm-project/vllm/issues/64460) a decode server slows down when its cache is full, and a comment asks for a comparison with the watermark. All our earlier tests used servers that do both jobs.

**What differs.** A prompt arrives ready-made and costs almost no computing. If the request is stopped, that delivery is not repeated: vLLM's NIXL connector says "Only trigger 1 KV transfer per request" ([source](https://github.com/vllm-project/vllm/blob/906ca8b5d9/vllm/distributed/kv_transfer/kv_connector/v1/nixl/pull_scheduler.py)). The decode server then recomputes the prompt and the answer so far. So the repeated work stays while the normal work shrinks, and avoiding stops should be worth more.

**Setup.** The six bursts of [../cpu-timing/PREDICTIONS.md](../cpu-timing/PREDICTIONS.md) (chat and long answers, 128 requests, three sets each), vLLM 0.36.0 on GitHub's 4-core Arm machines, Qwen2.5-0.5B, a cache of 32,768 tokens. Prompts are delivered by vLLM's own `DecodeBenchConnector`, which fills the cache with dummy values once per request. Each job runs four settings one after another on one machine: default and 5% watermark, prefix caching off and on. Four repetitions with rotated order: 24 jobs, 96 runs. Asynchronous scheduling is off, as in the earlier tests.

**What the replay expects** ([expect_decode.py](expect_decode.py), [expected.json](expected.json); times from the step costs fitted earlier on ordinary CPU runs):

| Prefix caching | Workload | Stops, default (three sets) | 5% | Modelled gain | Timed gain on the ordinary server |
|---|---|---|---|---|---|
| off | chat | 20, 46, 31 | 0, 1, 0 | +21.9, +29.2, +28.7% | +13.4% |
| off | long | 82, 74, 87 | 6, 5, 6 | +17.4, +19.7, +19.3% | +14.7% |
| on | chat | 20, 46, 31 | 0, 1, 0 | +5.3, +8.9, +9.9% | +3.8% |
| on | long | 82, 74, 87 | 6, 5, 6 | +11.0, +11.6, +11.4% | +7.8% |

| | Prediction | Probability |
|---|---|---|
| D1 | Stops, steps and scheduled tokens equal the replay in all 96 runs | 90% |
| D2 | Caching off: mean gain of the 5% watermark at least 20% on chat and 15% on long answers | 75% |
| D3 | Caching on: at least 5% on chat and 8% on long answers | 75% |
| D4 | In all four cells the gain is larger than the ordinary server's | 85% |
| D5 | In all four cells it is within 3 points of the modelled mean | 60% |

Gain = default seconds / watermark seconds - 1, in one job. Intervals use the three request sets as units.

**What this cannot show.** The size on a GPU, where reading a prompt is cheap compared with a step, so the repeated work weighs less. The network: prompts are ready at once, and the time a real transfer takes, during which its cache space is already reserved, is missing. Set-ups that fetch the cache again from another store after a stop. Arrivals over time. If D4 fails, we do not say that decode servers gain more.

## Added December 29, 2:21 PM, while the CPU runs are going and before any result was read: what a T4 would do
The same replay priced with the T4's recorded step times ([gpu_clock.py](gpu_clock.py)), means over three request sets (12 other sets in brackets); ranges are three forms of the clock:

| Server | Prefix caching | Chat, 5% watermark | Long answers, 5% watermark |
|---|---|---|---|
| Ordinary, timed | off | +6.4% | +5.5% |
| Ordinary, this clock | off | +6.7 to +6.8% | +5.5 to +5.6% |
| Decode only, this clock | off | +11.5% (+12.2%) | +5.7 to +5.8% (+6.6%) |
| Ordinary, timed | on | +1.2% | +2.5% |
| Ordinary, this clock | on | +1.9 to +2.5% | +2.7 to +4.8% |
| Decode only, this clock | on | +3.2 to +4.3% (+3.1 to +4.0%) | +2.7 to +5.1% (+3.7 to +5.9%) |

So the CPU should overstate it: on this GPU, chat would gain clearly more on a decode-only server and long answers about the same. Nothing here is timed on a decode-only GPU server yet.

## A GPU test, planned December 29, 2:22 PM, not run yet
Chat bursts only, prefix caching off, default against 5%, the same three request sets, two passes in opposite order: 12 runs on a free T4 ([gpu_decode.py](gpu_decode.py)). It starts after the runs that were already waiting for this card.

| | Prediction | Probability |
|---|---|---|
| G1 | The mean gain is above the 6.4% timed on the ordinary server | 85% |
| G2 | It lies between 8.5 and 14.5% (the clock says 11.5%) | 70% |

Fewer than 12 usable runs: numbers are shown, nothing is judged.
