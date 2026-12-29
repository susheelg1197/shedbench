# The GPU clock with the recorded steps instead of a straight line

**Timed since, Dec 29, 05:38:** the bursts with caching on gained 1.8% (2%) and 1.2% (5%) on chat, 3.0 and 2.5% on long answers, means of two passes ([results](bursts/RESULTS.md)). For the same three sets the corrected models below had said 2.2 to 3.0 and 1.2 to 2.5% on chat, 2.6 to 4.7 and 2.0 to 4.8% on long answers.

**Corrected 2026-12-29 03:53: the gains with caching on, below, are too low, on chat by 1 to 2 points.** An independent check found a cost we had left out. The clock charges a resumed request for its new tokens only. With caching on, those tokens sit on top of blocks that were found again (on chat under the default, on average 322 new tokens on 679 cached), and each new token also has to look at the cached ones. The one small recorded chat step of this kind (198 new tokens on 766 cached, 28 running) took 132 ms; this clock says 80, one with the missing cost 119. [context_clock.py](context_clock.py) joins the recorded steps to vLLM's scheduler, fits that cost in three forms and prices the bursts again:

| Bursts, caching on, modelled | Request sets | 2% | 5% | The table below said |
|---|---|---|---|---|
| Chat | the 3 timed ones | +2.2 to +2.7% | +1.2 to +1.8% | +1.1%, +0.1% |
| | 12 others | +2.1 to +2.5% | +1.3 to +1.8% | +1.2%, +0.2% |
| Long answers | the 3 timed ones | +2.6 to +4.2% | +2.0 to +3.9% | +2.5%, +1.7% |
| | 12 others | +2.8 to +4.2% | +2.6 to +4.3% | +2.5%, +2.3% |

Full reservation with the exact limit, same model, 3 timed sets: chat -2.5 to -3.1% with caching on, although it gained with caching off (+1.5% modelled, +3.6% timed); long answers -12.7 to -14.2% with caching on, -11.7% modelled and -8.5% timed with it off. The model is 2 to 3 points too hard on reservation, so read the direction, not the size. **Corrected Dec 29, 04:42:** on chat the direction was wrong too. With the cost of held context added ([held_clock.py](held_clock.py)), reservation on chat with caching on shows no clear difference from the default: -0.6 to 0.0% over the three forms, about -2 to +1% once the uncertain cost of cached context is varied by half either way, and single request sets differ in sign. On long answers it is 9 to 11% slower (7 to 12% over all variations tried). With caching off this clock gives +4.1 and -8.2%, against +3.6 and -8.5% timed. It puts the watermarks at +2.4 to +3.0% (2%) and +1.9 to +2.5% (5%) on chat, +2.9 to +4.7% and +2.7 to +4.8% on long answers. These are also means over three forms, not intervals; with the same variation the watermarks still gain (chat +1.3 to +3.9%, long +2.6 to +6.3%), but which of 2% and 5% is ahead on long answers is open. The clock was made after nine timed chat runs with caching on had been read, and was checked independently: refitted without the request set it is tested on, it misses the caching-off gains by at most 0.5 points on average.

Ranges are the means of three forms of the model, not confidence intervals. All three leave out one more cost, found on Dec 29: at the same number of running requests a step takes 0.65 ms longer per 1,000 tokens held in memory ([held_context.py](held_context.py)). With it the ranges are +1.9 to +3.0% on chat and +2.7 to +4.8% on long answers (next paragraph). Only 41 and 43 recorded steps sit on cached context, so treat every mean with caching on as good to about 1 point on chat and 1.5 on long answers. **So: about 1 to 4% on average in this cache, 2% not below 5% on chat, the two level on long answers.** The same cost is missing in the caching-on rows of [cache sizes](stairs_pools.py), [tokens per step](TOKENS-PER-STEP.md), [near capacity](../around-capacity/STAIRS.md), [both defaults on](../async/RESULTS.md) and [the order of requests](../ceiling/STAIRS-ORDER.md): those gains are probably too low as well. The rows with caching off are hardly touched.
Written 2026-12-29 03:07 before the first run. The straight-line clock misses jumps in the T4's step time (near 12, 16, 20 and 24 running requests). Expected with a clock read off the recorded steps: (S1) measured caching-off gains of 5% (5.5 long burst, 6.4 chat burst, 15.1 steady chat) come back within 1.5 points on the two bursts, 70%; (S2) with caching on both bursts stay between 1 and 5%, 80%; (S3) steady chat, caching on, stays between 1 and 6%, 65%. If S2 or S3 fails, the article's "about 1 to 5%" changes.

**S1 held for the bursts, S3 held, S2 failed:** with caching on, the chat burst gains 0.1%, not 1% or more.

The older pages here use a time model with one cost per step and one per token. The card's recorded steps look different. A step gets slower in jumps near certain batch sizes, and reading a short piece of prompt again costs about 0.18 ms per token, a long one about 0.3. A request that finds part of its blocks again has only a short piece to compute. This clock takes both from the recorded steps ([fit](stairs_fit.py), [values](stairs_fit.json)).

**Check with caching off**, 5% watermark against the default, tokens per second, 3 request sets:

| Case | GPU, timed | Old model | This clock |
|---|---|---|---|
| Burst, long answers | +5.5% | +3.9% | +4.8% |
| Burst, chat | +6.4% | +6.1% | +5.9% |
| Steady chat, at capacity | +5.6% (+0.1, +12.5, +4.1) | | +4.8% (0.0, +11.9, +2.5) |
| Steady chat, 1.4 times capacity | +15.1% (+16.3, +8.4, +20.8) | +9.6% | +18.6% (+19.2, +17.6, +19.0) |

**With caching on** (modelled, never timed on this GPU):

| Case | Request sets | 2% | 5% | Full reservation, exact limit |
|---|---|---|---|---|
| Burst, long answers | the 3 timed ones | +2.5% | +1.7% | -14.5% |
| | 12 others | +2.5% (+1.9 to +3.2) | +2.3% (+1.0 to +4.2) | -14.0% |
| Burst, chat | the 3 timed ones | +1.1% | +0.1% | -3.1% |
| | 12 others | +1.2% (-0.4 to +3.1) | +0.2% (-1.3 to +1.8) | -2.7% |
| 1.4 times capacity, long answers | the 3 timed ones | +3.8% | +3.5% | |
| | 12 others | +3.7% (+2.1 to +5.1) | +3.8% (+1.3 to +5.1) | |
| 1.4 times capacity, chat | the 3 timed ones | +4.2% | +2.7% (+5.6, +2.0, +0.6) | +0.5% |
| | 12 others | +1.8% (-0.5 to +5.2) | +0.5% (-1.7 to +5.0) | -1.1% |
| At capacity, chat | the 3 timed ones | +0.8% | +0.3% | -1.2% |

The clock comes from the runs of the same workload. Swapping the clocks between workloads moves the burst means by up to 2.3 points (12 other sets, 5%: long answers +2.3% with their own clock, +0.4% with the chat clock; chat +0.2% and +2.5%). An earlier version of this page said at most 0.5, which is true only between the two chat clocks. The 12 other chat sets for steady traffic overlap in their second part, so they are not fully independent.

**Shared prompts and cache sizes were priced again with the full step costs: [HELD-MORE.md](HELD-MORE.md).** Use those numbers; this paragraph and the next table are the version before. With the first 256 or 512 prompt tokens shared (15 sets, bursts), with the cost of cached context, means of the three forms ([context_shared.py](context_shared.py)): long answers +3.3 to +6.1% (2%) and +3.6 to +7.5% (5%) with 256 shared, 0 with 512, where the burst fits in memory. Chat +1.9 to +2.6% with 256, +3.4 to +4.7% with 512. The earlier figures, without that cost: 1.2 to 2.5%.

**Larger bursts and other cache sizes.** 256 requests, three sets each, change in modelled tokens per second against the default. In the largest cache a part of the steps runs more requests than any recorded step (62), so those rows rest on an extended curve.

| Workload | Pool, tokens | Caching | Watermark 2% | Watermark 5% | Steps beyond the recorded batch sizes |
|---|---|---|---|---|---|
| long | 16,384 | off | +3.4% (+3.5, +3.3, +3.5) | +5.1% (+5.4, +4.7, +5.0) | 0% |
| long | 16,384 | on | +1.8% (+1.7, +1.9, +1.8) | +2.2% (+2.5, +2.1, +2.2) | 0% |
| long | 32,768 | off | +6.5% (+6.6, +6.3, +6.6) | +7.1% (+7.1, +6.3, +7.9) | 0% |
| long | 32,768 | on | +3.5% (+3.5, +3.3, +3.8) | +3.6% (+3.5, +2.8, +4.4) | 0% |
| long | 65,536 | off | +8.2% (+8.2, +7.9, +8.7) | +8.3% (+8.3, +7.4, +9.3) | 35% |
| long | 65,536 | on | +4.8% (+5.1, +4.1, +5.0) | +4.7% (+5.2, +3.6, +5.4) | 35% |
| chat | 16,384 | off | +7.7% (+5.3, +8.8, +9.1) | +9.4% (+6.2, +11.2, +10.7) | 0% |
| chat | 16,384 | on | +1.3% (+0.5, +1.3, +2.0) | +1.1% (+0.3, +1.4, +1.5) | 0% |
| chat | 32,768 | off | +8.1% (+7.7, +10.6, +5.8) | +7.3% (+6.1, +10.5, +5.3) | 0% |
| chat | 32,768 | on | +1.4% (+0.9, +2.2, +1.0) | +0.2% (-0.7, +1.1, +0.1) | 0% |
| chat | 65,536 | off | +10.4% (+10.6, +9.9, +10.5) | +10.8% (+9.4, +11.2, +11.6) | 22% |
| chat | 65,536 | on | +2.5% (+3.0, +2.2, +2.4) | +2.5% (+1.9, +2.7, +2.9) | 22% |

**Reading.** See the correction at the top: about 1 to 4% on average. The clock also misses with caching off: 18.6% against 15.1% timed in steady overload, and full reservation comes out 3 points too slow on long answers (-11.9% against -8.5% timed). Our CPU server gained more, 4 to 9% timed: there, reading a prompt again is dearer compared with a step.

**For the GPU test that is still to come** ([PLAN-GPU.md](PLAN-GPU.md)): its predictions stay as written. The first version of this page lowered C1 to about 50%; with the correction there is no reason for that.

Run, in `vllm-kv-admission` after `run.sh`: `python gpu/prefix-caching/stairs_gpu.py work/src gpu/prefix-caching/stairs_fit.json OUT.json`; shared prompts: `stairs_shared.py`; steady traffic: `stairs_steady.py`; cache sizes: `stairs_pools.py`.
