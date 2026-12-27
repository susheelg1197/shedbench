# GPU check on Tesla T4, vLLM 0.36.0rc1.dev647+g2b62252d5 + PR #66680, Qwen/Qwen2.5-1.5B-Instruct, 128 requests per run

| Setting, cap | Runs | Seconds | Output tok/s | vs default, tok/s (each run) | vs default, tok/step | Preemptions | Recomputed | TTFT mean / p99 s | ITL p50 / p99 / max ms | Peak pool |
|---|---|---|---|---|---|---|---|---|---|---|
| default 1x | 3 | 98.5 | 326 | +0.0% +0.0% +0.0% | +0.0% +0.0% +0.0% | 28 | 24109 (17.0%) | 37.6 / 85.5 | 46 / 967 / 3618 | 100% |
| default 4x | 3 | 98.5 | 326 | +0.0% +0.0% +0.0% | +0.0% +0.0% +0.0% | 28 | 24109 (17.0%) | 37.6 / 85.5 | 46 / 976 / 3624 | 100% |
| wm0.05 1x | 3 | 92.5 | 347 | +6.6% +6.5% +6.3% | -1.6% -7.9% -1.9% | 1 | 564 (0.4%) | 35.3 / 78.9 | 45 / 719 / 2677 | 100% |
| wm0.05 4x | 3 | 92.7 | 347 | +6.5% +6.0% +6.4% | -1.6% -7.9% -1.9% | 1 | 564 (0.4%) | 35.3 / 79.0 | 45 / 724 / 2672 | 100% |
| full 1x | 3 | 95.0 | 338 | +3.7% +4.1% +3.1% | -8.9% -14.4% -11.0% | 0 | 0 (0.0%) | 37.0 / 81.6 | 43 / 582 / 2654 | 93% |
| full 4x | 3 | 104.1 | 308 | -7.2% -4.0% -5.5% | -34.8% -37.0% -36.1% | 0 | 0 (0.0%) | 43.5 / 92.7 | 33 / 421 / 1883 | 63% |

- G1 GPU counts equal the CPU scheduler's in all 18 runs: **HELD (18/18)**
- V2 watermark 0.05 beats the default on average at both caps: **HELD**
- V3 full at cap 1000 is at least 10% slower in every run: **MISSED**
- V4 full at the exact cap is within 4% on average: **HELD**
- V5 full at the exact cap is not slower on average: **HELD**
- V6 watermark 0.05 beats full at the exact cap on average: **HELD**
- repeat noise (1x against 4x, same schedule), largest: **0.3%**

Extra, asynchronous scheduling, one run each:

| Setting, cap | Runs | Seconds | Output tok/s | vs default, tok/s (each run) | vs default, tok/step | Preemptions | Recomputed | TTFT mean / p99 s | ITL p50 / p99 / max ms | Peak pool |
|---|---|---|---|---|---|---|---|---|---|---|
| default 1x | 1 | 78.9 | 336 | +0.0% | +0.0% | 14 | 13419 (11.0%) | 27.5 / 64.8 | 45 / 1462 / 3475 | 100% |
| default 4x | 1 | 78.9 | 336 | +0.0% | +0.0% | 14 | 13419 (11.0%) | 29.2 / 64.7 | 45 / 1423 / 3433 | 100% |
| wm0.05 1x | 1 | 73.9 | 359 | +6.7% | -1.4% | 0 | 0 (0.0%) | 26.7 / 60.4 | 44 / 853 / 2550 | 99% |
| wm0.05 4x | 1 | 74.3 | 357 | +6.2% | -1.4% | 0 | 0 (0.0%) | 25.5 / 60.7 | 44 / 849 / 2570 | 99% |
| full 1x | 1 | 75.6 | 351 | +4.3% | -8.9% | 0 | 0 (0.0%) | 26.6 / 63.4 | 41 / 583 / 2579 | 92% |
| full 4x | 1 | 84.2 | 315 | -6.3% | -34.6% | 0 | 0 (0.0%) | 34.4 / 72.9 | 32 / 471 / 1560 | 62% |
