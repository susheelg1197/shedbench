# In seconds: 18 runs on a Tesla T4, Dec 26, 2026
vLLM main 2b62252d plus the Python change of PR #66680 at 9766401f19, Qwen2.5-1.5B-Instruct, 128 requests at once with lognormal output lengths, a 32,768-token pool, prefix caching off, synchronous scheduling. Three seeds, settings in rotating order. Notebook: gpu/admission_gpu.ipynb.

| Setting, cap | Output tokens/s | Against the default, each run | In steps | Recomputed | First token, mean | Token gap p99 / max |
|---|---|---|---|---|---|---|
| default | 493 | - | - | 35.0% | 25.6 s | 286 ms / 8.9 s |
| watermark 0.05 | 520 | +6.1, +5.1, +5.4% | -2.6 to -4.5% | 2.3% | 24.5 s | 207 ms / 6.3 s |
| full, exact cap | 451 | -10.6, -7.8, -7.0% | -24.5 to -29.5% | 0 | 38.2 s | 161 ms / 1.6 s |
| full, 4x cap | 366 | -26.5, -27.0, -23.4% | -51.3 to -55.6% | 0 | 62.4 s | 129 ms / 0.2 s |

(The watermark and the default do not depend on the cap; their exact-cap rows are shown.)

| Prediction | Stated | Result |
|---|---|---|
| G1 counts equal the CPU scheduler's in all 18 runs | 85% | Held |
| G2 full at 4x is at least 25% slower in every run | 88% | **Missed**: one run was 23.4% slower |
| G3 watermark 0.05 beats the default on average | 85% | Held |
| G4 full at an exact cap is slower on average | 68% | Held |
| G5 that loss is smaller in seconds than in steps | 92% | Held |
| G6 watermark 0.05 beats full at an exact cap in every run | 85% | Held |
| G7 same schedule, 1x against 4x, within 3% | 60% | Held: 0.4% at most |

Neither kill rule fired. What full reservation does give: the longest pause between two tokens falls from about 9 s to 0.2-1.6 s, because nothing is stopped midway. Someone who cares more about smooth streams than throughput or first-token time could prefer it.
Limits: one small model, one old GPU, one pool size, one burst, synthetic lengths.
