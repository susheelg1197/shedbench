# In seconds, on real chat lengths: 18 runs on a Tesla T4, Dec 27, 2026
Same engine, model and pool as RESULTS-GPU.md. Prompt and output lengths are the first 128 requests of three windows of Azure's 2023 conversation trace (prompts over 3,000 tokens left out). One burst per run.

| Setting | Output tokens/s | Against the default, each run | Per step | Recomputed | First token, mean | Longest token gap |
|---|---|---|---|---|---|---|
| default | 326 | - | - | 17.0% | 37.6 s | 3.6 s |
| watermark 0.05 | 347 | +6.6, +6.5, +6.3% | -1.6 to -7.9% | 0.4% | 35.3 s | 2.7 s |
| full, exact cap | 338 | +3.7, +4.1, +3.1% | -8.9 to -14.4% | 0 | 37.0 s | 2.7 s |
| full, cap 1,000 | 308 | -7.2, -4.0, -5.5% | -34.8 to -37.0% | 0 | 43.5 s | 1.9 s |

One extra run each with vLLM's default asynchronous scheduling, no prediction: +6.7 / +4.3 / -6.3%.

| Prediction | Stated | Result |
|---|---|---|
| V1 counts equal the CPU scheduler's | 90% | Held, 18 of 18 |
| V2 watermark beats the default at both caps | 85% | Held |
| V3 full at cap 1,000 at least 10% slower in every run | 85% | **Missed**: 4.0-7.2% slower |
| V4 full at the exact cap within 4% | 75% | Held (+3.6% on average) |
| V5 full at the exact cap not slower | 55% | Held |
| V6 watermark beats full at the exact cap | 80% | Held |

**What changes.** As fixed before the run, the paper may no longer say that an exact cap costs throughput on real traffic. Here it gained 3-4%. On long synthetic answers it lost 7-11%. The difference is how long answers are next to prompts: with chat lengths, prompts take most of the time, so doing them twice is what hurts. Steps misled again, by more than before (-37% in steps, -4 to -7% in seconds), and the step-time model fitted on the first run was too pessimistic (-17%).
The fixed line for dropping the advice against a loose cap was a loss under 5%. The mean loss is 5.6%, so the advice stays, but it is much weaker for chat traffic.
Limits: one small model, one old GPU, one pool size, bursts, a 2023 trace, 128 requests per run.
