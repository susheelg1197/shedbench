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

Bursts and long answers hardly change: at most 1.2 points. Steady chat overload does: with caching on, the 2% watermark's gain falls from 4.2 to 1.6%, and with caching off from 17.6 to 9.8%. The 5% watermark falls less, from 2.7 to 2.3% with caching on. So our GPU numbers for steady chat are probably too favourable for someone who keeps vLLM's default block size. Time is modelled here, not measured, with step times recorded with blocks of 16.

[Burst rows for 16](block_burst_16.json) and [64](block_burst_64.json); block_size.sh rebuilds the rest.
