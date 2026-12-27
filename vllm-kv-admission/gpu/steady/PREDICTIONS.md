# Steady arrivals on the GPU: predictions of 2026-12-27, before any GPU run of it
The rules are coded in analyze.py (`verdicts`) and are judged per workload, only when all 33 runs of that workload are done.

**Why.** Every timed run so far is one burst of 128 requests, and 9-46% of each run is a tail with nothing left to admit.

**Setup.** Engine, model, pool and card as before (Tesla T4, Qwen2.5-1.5B-Instruct, vLLM 2b62252d plus PR #66680 at 9766401f, 32,768 tokens, synchronous, prefix caching off). Poisson arrivals in wall-clock time, the same for every setting. `max_tokens` is the exact length.
- Loads: 0.85, 1.0 and 1.4 times 340 output tokens/s (chat) and 550 (long). These capacities are not direct measurements. The burst runs bracket them: 326 and 492 over the whole burst; about 351 and 605 while requests were waiting. vLLM's scheduler with a clock fitted to those runs levels off near 340 and 550.
- Window: 75 s after a warm-up of 45 s (chat) or 50 s (long). Arrivals go on afterwards, for at most 30 s, so that late first tokens and open pauses are seen. What is still open then counts as a lower bound. Exact rules: steady.py.
- 3 seeds. Default, watermark 2%, watermark 5%, full reservation; watermark 2% is left out at 0.85. 33 runs per workload, one session each.

## Known before writing
1. Burst runs on the GPU, tokens/s against the default: watermark 5% +6.4% on chat and +5.5% on long; full, exact, +3.6% and -8.5%.
2. CPU runs with arrivals over time (steps, not seconds). Synthetic lengths at load 0.9: the default recomputed 5% on short and 18% on long.
3. **The exact runs of this test were simulated**: the same arrivals, vLLM's real scheduler, and a modelled clock (cpu_clock.py; output in simulated.json, where "+" marks the second clock). Mean of the three seeds, tokens/s against the default, with the clock fitted on the workload itself / on both workloads:

| | chat 0.85 | chat 1.0 | chat 1.4 | long 0.85 | long 1.0 | long 1.4 |
|---|---|---|---|---|---|---|
| Watermark 2% | +0.2 / +0.2 | +2.1 / +1.9 | +9.4 / +16.4 | 0 / 0 | +0.4 / +1.5 | +4.5 / +14.5 |
| Watermark 5% | +0.2 / +0.2 | +1.9 / +1.9 | +9.6 / +17.3 | 0 / 0 | +0.3 / +1.5 | +5.5 / +18.8 |
| Full, exact | 0 / +0.1 | +1.2 / +1.6 | +7.5 / +15.5 | 0 / -0.2 | -1.5 / +1.1 | -4.8 / +5.8 |

The second clock is known to be poor (it predicted no loss for full reservation on long bursts; 8.5% was measured), so the first one carries more weight. Every probability below was lowered from what the simulation alone says, because the clock is a model.

4. Mean time to first token in the simulation (own clock), default / watermark 5% / full: chat 0.5 / 0.5 / 0.7 s at 0.85, 1.6 / 1.4 / 2.0 at 1.0, 24 / 18 / 21 at 1.4; long 0.1 / 0.1 / 0.2, 0.2 / 0.3 / 2.7, 16 / 14 / 27.
5. At load 1.0, seed 0 never fills the memory in the simulation, on either workload. All settings then make the same decisions, so only two of three seeds can show a difference there.
6. In five-minute simulated windows at 1.4 the watermark's gain on long is larger (+7.1%) and the loss from full reservation smaller (-4.8% instead of -6.7% over eight seeds). The short window is therefore biased by a few points on long.

## Predictions
| | Statement (means are over three seeds) | Chat | Long |
|---|---|---|---|
| S1a | At 1.4 the default's queue grows by 10 or more requests within the window, in every run | 95% | 93% |
| S1b | At 1.0 the default's queue at the end of the window is at most 5 on average | 80% | 75% |
| S2 | At 0.85 watermark 5% serves within 1% of the default's tokens/s | 92% | 94% |
| S3 | At 0.85 watermark 5% does **not** shorten the mean first token by 0.2 s or more | 90% | 93% |
| S4 | At 1.0 watermark 5% is within 3% of the default in tokens/s | 72% | 82% |
| S5 | At 1.0 watermark 5% has a shorter longest pause | 80% | 65% |
| S6 | At 1.4 watermark 5% serves more tokens/s than the default in every run | 88% | 88% |
| S7 | At 1.4 the mean gain is at least 4% | 82% | 72% |
| S8 | At 1.4 watermark 2% is within 2% of watermark 5% | 78% | 65% |
| S9 | At 1.4 full reservation is faster than the default (chat), slower (long) | 85% | 78% |
| S10 | At 1.4 full reservation is slower than watermark 5% | 72% | 92% |
| S11 | At 1.0 full reservation's mean first token is at least 1 s later than the default's | - | 78% |
| S12 | At 0.85 watermark 5% has a **later** p99 first token than the default | 60% | - |
| S13 | Every run passes the length, stop-count and token-balance checks, and replay.py finds every step equal to the CPU scheduler's | 80% | 80% |

## Consequences for the paper, fixed now
**Against our advice**
- **S2 and S3 hold:** the abstract, Section 7 and the conclusion say that a watermark brings nothing measurable at 0.85 of capacity, and that its throughput gain is a result for a server with a queue. "A good first value to try" becomes "a cheap guard for overload".
- **S12 holds:** the paper adds that a watermark makes some requests wait longer on a server that is not overloaded, with the measured size.
- **S6 fails on a workload:** "fastest in every run" is limited to bursts for that workload, in the abstract too. If the mean gain at 1.4 is zero or below, the advice to try 5% is withdrawn for that workload.
- **S7 fails but S6 holds:** the paper reports the smaller figure from steady arrivals first and the burst figure second.
- **S4 fails with the watermark behind:** the advice gets a warning against using it near capacity.
- **S4 fails with the watermark ahead:** the gain near capacity is reported with its interval, and the advice is not limited to a server with a growing queue.
- **S10 fails (full reservation as fast or faster):** the paper names full reservation as an equal or better choice for that workload when limits are exact, and drops "it was the fastest in neither workload".
- **S9 fails:** the claim that the sign depends on the workload is limited to bursts.

**Other outcomes**
- **S8 fails with 2% behind:** the hint that 2% may be enough is dropped for that workload. With 2% ahead by more than 2%: the advice names 2-5%.
- **S11 holds:** the paper adds that full reservation, even with exact limits, starts to queue at a load that the default still carries on long answers.
- **S5 fails:** no claim about pauses near capacity.
- **S1a fails:** the load is not called "above saturation", and S6-S10 are not judged for that workload.
- **S1b fails:** the middle load is reported as "already above capacity".
- **S13 fails:** a run that fails a check is not used. If more than 3 of 33 fail, no result of that workload is used.
- If the differences at 1.4 have a 95% interval that includes zero, the paper gives the interval and does not call the setting faster, even if S6 holds.
- Results go into the paper whatever they are. Burst results stay, labelled as bursts. If only the chat half is measured, the paper says that long answers under steady arrivals were not timed.

## Not answered by this test
Stationary behaviour above capacity (there the first-token time grows with the length of the run), loose limits, other arrival patterns, other models or cards. The times are for synchronous scheduling.
