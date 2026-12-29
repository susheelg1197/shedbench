# Block size: 64 tokens, vLLM's default, against our 16

Written 2026-12-29 18:17, before any of these runs. Script: block_size.sh.

vLLM raised its default block size from 16 to 64 tokens on November 5, 2026 ([#63231](https://github.com/vllm-project/vllm/pull/63231)). Our GPU runs set 16 and our CPU runs 32, and the pages did not say that 16 is no longer the default. With 64, the same cache of 32,768 tokens has 512 blocks instead of 2,048. Each running request leaves about 32 tokens of its last block unused instead of 8, so the cache is a few percent smaller in practice, and a stopped request finds only whole blocks of 64 again.

Recorded step times of the T4, three request sets per cell, bursts and steady load 1.4.
- B1 (70%): with caching on, the 5% watermark's mean gain stays between -0.5 and 5% on all four workloads.
- B2 (60%): with caching on, no mean gain of the 2% or 5% watermark moves by more than 1.5 points against blocks of 16.
- B3 (65%): with caching off, the gains stay at least 3% on all four.
Consequence: if B1 or B2 fails, the article names the block size as a limit. Either way it states ours.

## Result, December 29

B1 and B3 held, **B2 failed**.

| Workload | Setting | Caching | 16 | 64 |
|---|---|---|---|---|
| chat, burst | wm0.02 | off | +6.7% | +5.5% |
| chat, burst | wm0.02 | on | +1.1% | +0.7% |
| chat, burst | wm0.05 | off | +5.9% | +5.5% |
| chat, burst | wm0.05 | on | +0.1% | -0.3% |
| chat, steady 1.4 | wm0.02 | off | +17.6% | +9.8% |
| chat, steady 1.4 | wm0.02 | on | +4.2% | +1.6% |
| chat, steady 1.4 | wm0.05 | off | +18.6% | +11.9% |
| chat, steady 1.4 | wm0.05 | on | +2.7% | +2.3% |
| long, burst | wm0.02 | off | +5.0% | +4.1% |
| long, burst | wm0.02 | on | +2.5% | +2.0% |
| long, burst | wm0.05 | off | +4.8% | +4.6% |
| long, burst | wm0.05 | on | +1.7% | +1.9% |
| long, steady 1.4 | wm0.02 | off | +6.8% | +7.0% |
| long, steady 1.4 | wm0.02 | on | +3.8% | +3.9% |
| long, steady 1.4 | wm0.05 | off | +7.3% | +7.8% |
| long, steady 1.4 | wm0.05 | on | +3.5% | +4.0% |

Bursts and long answers hardly change: at most 1.2 points. In steady chat overload the table shows a clear drop, from 4.2 to 1.6% for the 2% watermark with caching on. **That drop does not hold up.** An earlier version of this page, public for about half an hour, took it as real.

## Eight request sets, not planned before the first result

The same replay of chat at 1.4 times capacity, with the five extra request sets of ../steady/extra added:

| Caching | Watermark | Blocks, tokens per step | First three sets | All eight sets (95% interval) | Against 16 and 8,192, pair by pair |
|---|---|---|---|---|---|
| on | 2% | 16, 8,192 | +4.2% | +2.1% (-0.2 to +4.4) |  |
| on | 2% | 64, 8,192 | +1.6% | +1.6% (+0.1 to +3.1) | -0.5 (-3.4 to +2.4) |
| on | 2% | 16, 2,048 | +2.0% | +1.2% (+0.1 to +2.3) | -0.9 (-2.7 to +0.9) |
| on | 2% | 64, 2,048 | +1.5% | +1.2% (+0.3 to +2.0) | -0.9 (-3.0 to +1.2) |
| on | 5% | 16, 8,192 | +2.7% | +1.8% (+0.2 to +3.3) |  |
| on | 5% | 64, 8,192 | +2.3% | +1.4% (+0.1 to +2.7) | -0.4 (-2.2 to +1.4) |
| on | 5% | 16, 2,048 | +1.0% | +0.4% (-0.6 to +1.3) | -1.4 (-2.9 to +0.1) |
| on | 5% | 64, 2,048 | +0.8% | +0.6% (-0.2 to +1.4) | -1.1 (-2.6 to +0.4) |
| off | 2% | 16, 8,192 | +17.6% | +11.0% (+5.7 to +16.3) |  |
| off | 2% | 64, 8,192 | +9.8% | +8.5% (+4.3 to +12.8) | -2.5 (-8.1 to +3.2) |
| off | 2% | 16, 2,048 | +11.4% | +8.4% (+5.2 to +11.6) | -2.6 (-5.4 to +0.2) |
| off | 2% | 64, 2,048 | +10.1% | +8.7% (+4.8 to +12.7) | -2.2 (-7.1 to +2.6) |
| off | 5% | 16, 8,192 | +18.6% | +11.5% (+6.0 to +16.9) |  |
| off | 5% | 64, 8,192 | +11.9% | +9.1% (+4.6 to +13.6) | -2.4 (-6.7 to +1.9) |
| off | 5% | 16, 2,048 | +11.0% | +8.0% (+4.8 to +11.1) | -3.5 (-6.9 to -0.0) |
| off | 5% | 64, 2,048 | +10.5% | +8.7% (+4.9 to +12.5) | -2.7 (-7.1 to +1.6) |

With caching on, no setting's gain differs clearly from the one with blocks of 16 and 8,192 tokens per step. The larger finding is about the request sets: the first three, which our GPU runs used, are the favourable ones. Over eight, the 2% watermark gains 2.1% with caching on instead of 4.2%, and 11.0% with caching off instead of 17.6%. Time is modelled here, not measured, with step times recorded with blocks of 16.

[Burst rows for 16](block_burst_16.json) and [64](block_burst_64.json); block_size.sh rebuilds the rest.
