# Tokens per step: 2,048 against 8,192

**Note, Dec 29, 2026:** the first part of this page uses the older straight-line clock. It is redone with recorded step times at the end.

Written 2026-12-28 06:44 before any of these runs. `vllm serve` allows 8,192 tokens per step on cards with 70 GB or more, and 2,048 on smaller ones such as our T4. Our runs used 8,192. Same replay as in README.md, modelled seconds, steady load 1.4 and the bursts, with 2,048.
- T1 (75%): with caching on, the 5% watermark's mean gain stays between 0 and 4% on all four workloads.
- T2 (70%): no mean gain moves by more than 1.5 points against 8,192, caching on.
- T3 (65%): with caching off, the gains stay at least 3% on all four.
Consequence: if T1 or T2 fails, the article names the setting as a limit of its advice.

## Result

Change in modelled tokens/s against the default, mean of 3.

| Workload | Setting | Caching | 8,192 | 2,048 |
|---|---|---|---|---|
| chat, burst | wm0.02 | off | +6.1% | +6.2% |
| chat, burst | wm0.02 | on | +1.7% | +1.5% |
| chat, burst | wm0.05 | off | +6.1% | +6.3% |
| chat, burst | wm0.05 | on | +1.4% | +1.3% |
| chat, burst | full | off | +4.1% | +4.5% |
| chat, burst | full | on | -0.6% | -0.5% |
| chat, steady 1.4 | wm0.02 | off | +9.4% | +9.4% |
| chat, steady 1.4 | wm0.02 | on | +2.4% | +2.7% |
| chat, steady 1.4 | wm0.05 | off | +9.6% | +9.5% |
| chat, steady 1.4 | wm0.05 | on | +2.2% | +2.6% |
| chat, steady 1.4 | full | off | +7.5% | +7.5% |
| chat, steady 1.4 | full | on | +0.3% | +0.7% |
| long, burst | wm0.02 | off | +3.8% | +4.0% |
| long, burst | wm0.02 | on | +1.9% | +2.2% |
| long, burst | wm0.05 | off | +3.9% | +4.0% |
| long, burst | wm0.05 | on | +1.7% | +1.9% |
| long, burst | full | off | -7.0% | -7.1% |
| long, burst | full | on | -9.1% | -8.9% |
| long, steady 1.4 | wm0.02 | off | +4.5% | +4.6% |
| long, steady 1.4 | wm0.02 | on | +2.6% | +2.5% |
| long, steady 1.4 | wm0.05 | off | +5.5% | +5.6% |
| long, steady 1.4 | wm0.05 | on | +2.9% | +2.9% |
| long, steady 1.4 | full | off | -4.8% | -4.8% |
| long, steady 1.4 | full | on | -7.2% | -7.2% |

T1, T2 and T3 held; the largest move against 8,192 is 0.4 points. Other vLLM defaults we changed: asynchronous scheduling (timed once per setting on chat, same order, ../../RESULTS-GPU-TRACE.md) and the limit on running requests (never reached).

## Again with recorded step times

Written 2026-12-29 03:50, before the run. Script: stairs_2048.sh.
- T1b (75%): with caching on, the 5% watermark's mean gain stays between -0.5 and 5% on all four workloads.
- T2b (70%): with caching on, no mean gain of the 2% or 5% watermark moves by more than 1.5 points against 8,192.
- T3b (60%): with caching off, the gains stay at least 3% on all four.

| Workload | Setting | Caching | 8,192 | 2,048 |
|---|---|---|---|---|
| chat, burst | wm0.02 | off | +6.7% | +6.6% |
| chat, burst | wm0.02 | on | +1.1% | +1.1% |
| chat, burst | wm0.05 | off | +5.9% | +6.2% |
| chat, burst | wm0.05 | on | +0.1% | +0.4% |
| chat, steady 1.4 | wm0.02 | off | +17.6% | +11.4% |
| chat, steady 1.4 | wm0.02 | on | +4.2% | +2.0% |
| chat, steady 1.4 | wm0.05 | off | +18.6% | +11.0% |
| chat, steady 1.4 | wm0.05 | on | +2.7% | +1.0% |
| long, burst | wm0.02 | off | +5.0% | +5.2% |
| long, burst | wm0.02 | on | +2.5% | +2.9% |
| long, burst | wm0.05 | off | +4.8% | +4.8% |
| long, burst | wm0.05 | on | +1.7% | +2.1% |
| long, steady 1.4 | wm0.02 | off | +6.8% | +6.6% |
| long, steady 1.4 | wm0.02 | on | +3.8% | +3.8% |
| long, steady 1.4 | wm0.05 | off | +7.3% | +7.1% |
| long, steady 1.4 | wm0.05 | on | +3.5% | +3.4% |

T1b and T3b held. **T2b failed:** in steady chat overload with caching on, the 2% watermark's gain moves by 2.2 points (4.2 to 2.0%). With 2,048 tokens per step the gains stay above zero in all eight cases with caching on. The clock leaves out the cost of cached context ([STAIRS.md](STAIRS.md)), so the chat gains with caching on are probably 1 to 2 points too low in both columns.

**Added December 29:** three request sets are too few for the steady chat rows. Over eight sets the 2% watermark with caching on gains 2.1% with 8,192 and 1.2% with 2,048 tokens per step, a difference within the noise ([table](BLOCK-SIZE.md)).
