# The GPU clock with the recorded steps instead of a straight line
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

The clock comes from the runs of the same workload. Swapping the clocks between workloads moves the burst means by at most 0.5 points for the watermarks. The 12 other chat sets for steady traffic overlap in their second part, so they are not fully independent.

With the first 256 or 512 prompt tokens shared (15 sets, bursts): long answers +2.5% at both settings with 256 shared, 0 with 512, where the burst fits in memory. Chat +1.4% (2%) and +1.2% (5%) with 256, +2.5% at both with 512.

**Reading.** On this card, with caching on, expect 2 to 4% on long answers and 0 to 2% on chat. 2% does as well as 5% or better. The older figure of "1 to 5%" is withdrawn. Our CPU server gained more, 4 to 9% timed: there, reading a prompt again is dearer compared with a step.

**For the GPU test that is still to come** ([PLAN-GPU.md](PLAN-GPU.md)): its predictions stay as written. By this clock C1 (chat, 5%, ahead in all three runs) is now less likely than the 70% given there, about 50%.

Run, in `vllm-kv-admission` after `run.sh`: `python gpu/prefix-caching/stairs_gpu.py work/src gpu/prefix-caching/stairs_fit.json OUT.json`; shared prompts: `stairs_shared.py`; steady traffic: `stairs_steady.py`.
