# GPU check on Tesla T4, vLLM 0.36.0rc1.dev647+g2b62252d5 + PR #66680, Qwen/Qwen2.5-1.5B-Instruct, 128 requests per run

| Setting, cap | Runs | Seconds | Output tok/s | vs default, tok/s (each run) | vs default, tok/step | Preemptions | Recomputed | TTFT mean / p99 s | ITL p50 / p99 / max ms | Peak pool |
|---|---|---|---|---|---|---|---|---|---|---|
| default 1x | 3 | 126.8 | 493 | +0.0% +0.0% +0.0% | +0.0% +0.0% +0.0% | 85 | 44560 (35.0%) | 25.6 / 75.7 | 47 / 286 / 8931 | 100% |
| default 4x | 3 | 127.0 | 492 | +0.0% +0.0% +0.0% | +0.0% +0.0% +0.0% | 85 | 44560 (35.0%) | 25.6 / 75.8 | 47 / 286 / 9001 | 100% |
| wm0.05 1x | 3 | 120.1 | 520 | +6.1% +5.1% +5.4% | -2.6% -4.5% -3.6% | 5 | 2970 (2.3%) | 24.5 / 69.0 | 46 / 207 / 6331 | 100% |
| wm0.05 4x | 3 | 120.3 | 519 | +5.4% +5.0% +6.0% | -2.6% -4.5% -3.6% | 5 | 2970 (2.3%) | 24.5 / 69.3 | 46 / 210 / 6346 | 100% |
| full 1x | 3 | 138.7 | 451 | -10.6% -7.8% -7.0% | -29.5% -25.5% -24.5% | 0 | 0 (0.0%) | 38.2 / 93.5 | 38 / 161 / 1610 | 73% |
| full 4x | 3 | 170.6 | 366 | -26.5% -27.0% -23.4% | -53.6% -55.6% -51.3% | 0 | 0 (0.0%) | 62.4 / 133.7 | 26 / 129 / 196 | 45% |

- G1 GPU counts equal the CPU scheduler's in all 18 runs: **HELD (18/18)**
- G2 full at 4x is at least 25% slower than default (tok/s), every run: **MISSED**
- G3 watermark 0.05 is faster than default in mean tok/s, both caps: **HELD**
- G4 full at 1x is slower than default in mean tok/s: **HELD**
- G5 that loss is smaller in seconds than in steps: **HELD**
- G6 watermark 0.05 beats full at 1x in every run: **HELD**
- G7 repeat noise (1x against 4x, same schedule) within 3% in every pair: **HELD (largest 0.4%)**
- KILL full at 1x is faster than default in all 3 runs: **not triggered**
- KILL full at 4x is not slower than default on average: **not triggered**
