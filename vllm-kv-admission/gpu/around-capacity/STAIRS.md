# The near-capacity replay with recorded step times

**Note, Dec 29, 2026:** the recorded-step clock used here leaves out the cost of cached context, so the watermarks' gains with caching on are probably too low, on chat by 1 to 2 points ([STAIRS.md](../prefix-caching/STAIRS.md)). Priced again on Dec 29 with those costs: [HELD.md](HELD.md). It reverses one line below: on chat, 5% does not delay the first token at or above capacity.
Written 2026-12-29 03:15, before the runs. [RESULTS.md](RESULTS.md) says that its clock runs up to 9.9% fast and that the first tokens come up to 46% too early. The clock in [../prefix-caching/STAIRS.md](../prefix-caching/STAIRS.md) reads the step times off the T4's own records. The same 864 replays are repeated with it. Loads stay defined as before.

Expected: (T1) against the 15 GPU runs at 0.85 and 1.0, tokens per second within 5% in every run, 75%; (T2) 2% still costs no throughput on average (no mean change below -0.3%) at any load on either workload, 80%; (T3) at 1.0, 2% delays the mean first token of long answers by more than 0.015 s, the old figure, 60%.

**Results: T1, T2 and T3 held** (T3 barely: 0.016 s).

**The check.** Tokens per second came out within 2% of the GPU in all 15 runs (old clock: up to 9.9% off), the mean first token up to 29% off (old: 46%). On the busiest set 2% gained 13.6% on the GPU and 11.9% here (old: 4.6%). The step times come from the same steady chat runs, so this shows that the clock fits them, not that it holds elsewhere. No GPU run near capacity had long answers, code or caching on.

**2% costs no throughput on average at any load**, as before. **5% is worse than we said:** on chat it now makes the mean first token later at every load.

| Load | Workload | Watermark | Sets with stops: default, watermark | Stops per set | Same schedule | Tokens/s | Mean first token, s | Median first token, s | Longest pause, s |
|---|---|---|---|---|---|---|---|---|---|
| 0.85 | chat | 0.02 | 14, 2 of 36 | 2.7, 0.1 | 17 of 36 | -0.02% (-0.09 to +0.06) | 1.00 -0.001 (-0.050 to +0.048) | 0.78 -0.009 | 1.56 -0.01 |
| 0.85 | chat | 0.05 | 14, 0 of 36 | 2.7, 0.0 | 16 of 36 | +0.02% (-0.11 to +0.14) | 1.00 +0.051 (+0.008 to +0.094) | 0.78 +0.044 | 1.56 -0.04 |
| 0.85 | long | 0.02 | 1, 1 of 36 | 0.2, 0.0 | 35 of 36 | +0.00% (-0.00 to +0.00) | 0.17 +0.002 (-0.002 to +0.006) | 0.16 -0.000 | 0.27 +0.00 |
| 0.85 | long | 0.05 | 1, 0 of 36 | 0.2, 0.0 | 34 of 36 | -0.00% (-0.00 to +0.00) | 0.17 +0.008 (-0.008 to +0.023) | 0.16 +0.000 | 0.27 -0.03 |
| 1.0 | chat | 0.02 | 31, 16 of 36 | 12.1, 0.7 | 4 of 36 | +0.71% (+0.25 to +1.18) | 3.63 -0.158 (-0.282 to -0.034) | 3.11 -0.155 | 2.06 -0.46 |
| 1.0 | chat | 0.05 | 31, 2 of 36 | 12.1, 0.1 | 2 of 36 | +0.18% (-0.31 to +0.68) | 3.63 +0.145 (+0.058 to +0.233) | 3.11 +0.145 | 2.06 -0.52 |
| 1.0 | long | 0.02 | 11, 7 of 36 | 2.1, 0.4 | 24 of 36 | +0.07% (-0.01 to +0.15) | 0.23 +0.016 (+0.005 to +0.027) | 0.17 +0.000 | 0.57 -0.05 |
| 1.0 | long | 0.05 | 11, 1 of 36 | 2.1, 0.0 | 19 of 36 | +0.06% (-0.05 to +0.17) | 0.23 +0.067 (+0.023 to +0.111) | 0.17 +0.001 | 0.57 -0.23 |
| 1.1 | chat | 0.02 | 36, 25 of 36 | 20.4, 1.3 | 0 of 36 | +0.95% (+0.53 to +1.36) | 8.04 -0.325 (-0.496 to -0.154) | 7.64 -0.316 | 2.22 -0.47 |
| 1.1 | chat | 0.05 | 36, 0 of 36 | 20.4, 0.0 | 0 of 36 | +0.32% (-0.16 to +0.80) | 8.04 +0.313 (+0.118 to +0.508) | 7.64 +0.343 | 2.22 -0.72 |
| 1.1 | long | 0.02 | 23, 20 of 36 | 10.1, 2.2 | 11 of 36 | +0.36% (+0.18 to +0.53) | 0.63 +0.019 (-0.003 to +0.041) | 0.25 +0.006 | 1.47 -0.35 |
| 1.1 | long | 0.05 | 23, 6 of 36 | 10.1, 0.3 | 8 of 36 | +0.25% (+0.10 to +0.41) | 0.63 +0.214 (+0.141 to +0.287) | 0.25 +0.044 | 1.47 -0.82 |
| 1.2 | chat | 0.02 | 36, 26 of 36 | 22.6, 1.7 | 0 of 36 | +1.60% (+1.05 to +2.14) | 13.84 -0.625 (-0.836 to -0.414) | 13.99 -0.749 | 2.40 -0.76 |
| 1.2 | chat | 0.05 | 36, 0 of 36 | 22.6, 0.0 | 0 of 36 | +0.90% (+0.42 to +1.39) | 13.84 +0.207 (+0.039 to +0.375) | 13.99 +0.153 | 2.40 -0.80 |
| 1.2 | long | 0.02 | 36, 31 of 36 | 29.0, 7.2 | 0 of 36 | +1.41% (+1.00 to +1.81) | 2.43 -0.133 (-0.266 to +0.000) | 1.48 +0.097 | 3.48 -0.58 |
| 1.2 | long | 0.05 | 36, 18 of 36 | 29.0, 1.0 | 0 of 36 | +1.25% (+0.86 to +1.65) | 2.43 +0.300 (+0.201 to +0.399) | 1.48 +0.414 | 3.48 -1.79 |

The 99th percentile of the first token on long answers rose at 2% by 0.17 s (from 0.92) at 1.0 and 0.30 s (from 2.96) at 1.1; at 5% by 0.60 and 1.35 s.

## Code completion
Not foreseen when this page was started: with this clock the default serves about 52 output tokens per second on code, not 70, so the loads of [RESULTS-CODE.md](RESULTS-CODE.md) were overloads. The table uses 52 (`code_capacity_stairs.json`). The clock was fitted on chat, not on code. Every change of throughput has an interval that includes zero. Changes of about 1% also appear where nothing was stopped, so they are noise of a 75-second window. By the old page's rule D1 (at most a small change at 0.85) this counts as failed.

| Load | Watermark | Stops per set: default, watermark | Tokens/s | Mean first token, s: default, change | Median, change | 99th percentile, change | Longest pause, s: default, change |
|---|---|---|---|---|---|---|---|
| 0.85 | 0.02 | 0.0, 0.0 | +1.05% (-0.81 to +2.92) | 1.39, -0.007 (-0.025 to +0.012) | -0.011 | +0.091 | 2.69, -0.05 |
| 0.85 | 0.05 | 0.0, 0.0 | +1.15% (-0.98 to +3.27) | 1.39, -0.002 (-0.021 to +0.017) | -0.010 | +0.070 | 2.69, -0.05 |
| 1.0 | 0.02 | 0.2, 0.0 | +0.26% (-0.31 to +0.83) | 3.27, -0.019 (-0.177 to +0.138) | -0.074 | -0.005 | 2.74, +0.04 |
| 1.0 | 0.05 | 0.2, 0.0 | +0.31% (-0.58 to +1.19) | 3.27, +0.035 (-0.037 to +0.106) | -0.009 | -0.209 | 2.74, +0.08 |
| 1.1 | 0.02 | 0.5, 0.0 | -0.01% (-1.01 to +0.98) | 6.58, -0.067 (-0.208 to +0.074) | -0.182 | +0.132 | 2.83, -0.07 |
| 1.1 | 0.05 | 0.5, 0.0 | +0.95% (-0.14 to +2.04) | 6.58, +0.053 (-0.116 to +0.222) | -0.001 | +0.313 | 2.83, +0.13 |
| 1.3 | 0.02 | 1.1, 0.0 | +1.21% (-0.33 to +2.76) | 16.18, -0.278 (-0.585 to +0.029) | -0.299 | -0.285 | 2.70, +0.06 |
| 1.3 | 0.05 | 1.1, 0.0 | +0.86% (-0.50 to +2.21) | 16.18, +0.183 (-0.208 to +0.573) | +0.256 | +0.271 | 2.70, +0.19 |

Run: `replay_stairs.py`, `replay_code_stairs.py`, `check_stairs.py`, each as described in its first lines.
