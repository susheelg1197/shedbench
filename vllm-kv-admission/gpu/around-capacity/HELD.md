# The near-capacity replay with the full step costs
Written 2026-12-29 05:07. [STAIRS.md](STAIRS.md) left out two costs: a resumed request looking at its cached context, and steps getting slower as the memory fills. [held_replay.py](held_replay.py) repeats its 864 replays with both ([held_clock.py](../prefix-caching/held_clock.py)), in three forms of the model. No predictions were written for this repeat. Everything is modelled time; prefix caching on, 36 request sets per workload and load.

| Mean over 36 sets, range over three forms | 2%: tokens/s | 2%: mean first token | 5%: tokens/s | 5%: mean first token |
|---|---|---|---|---|
| Chat, 0.85 | +0.2 to +0.3% | 0.03 to 0.05 s sooner | +0.1 to +0.3% | unchanged |
| Chat, 1.0 | +1.0 to +1.3% | 0.26 to 0.35 s sooner | +0.7 to +0.9% | 0.05 to 0.15 s sooner |
| Chat, 1.1 | +1.1 to +1.5% | 0.47 to 0.69 s sooner | +1.0 to +1.4% | 0.12 to 0.33 s sooner |
| Chat, 1.2 | +1.8 to +2.3% | 0.81 to 1.08 s sooner | +1.6 to +2.2% | 0.30 to 0.59 s sooner |
| Long answers, 0.85 | 0.0% | unchanged | 0.0% | unchanged |
| Long answers, 1.0 | +0.1% | 0.01 s later | +0.1% | 0.03 to 0.04 s later |
| Long answers, 1.1 | +0.3 to +0.6% | unchanged | +0.3 to +0.6% | 0.09 to 0.13 s later |
| Long answers, 1.2 | +1.2 to +1.9% | 0.11 to 0.27 s sooner | +1.3 to +2.2% | 0 to 0.20 s later |

**What changes.** STAIRS.md said that 5% makes the first token on chat later at every load. With the full costs that is true at none of the loads from 1.0 up. **What stays.** 2% costs no throughput on average at any load, and on long answers the slowest first tokens get slower: the 99th percentile rises by 0.4 to 0.5 s at 1.1 with 2% (from 2.2 to 2.4), and by 1.0 to 1.1 s with 5%.

**Checked against the GPU** (15 chat runs at 0.85 and 1.0, caching off; `held_replay.py work/src check`, first form): tokens per second within 2.1% in 14 runs. In the 15th, the default on the busiest set at 1.0, the replay is 7.8% too fast (17 stops instead of 23, first token 3.6 s instead of 5.5). So it understates what the default loses there. First tokens are up to 34% too early. STAIRS.md came closer in tokens per second (2% in all 15), because its clock was fitted on these same runs. No GPU run near capacity had long answers or caching on. Code completion was not repeated.

## Every form
| Load | Workload | Watermark | Form | Tokens/s | Mean first token, s | 99th percentile, s | Longest pause, s |
|---|---|---|---|---|---|---|---|
| 0.85 | chat | 0.02 | attention | +0.26% (-0.03 to +0.56) | 0.96 -0.038 (-0.095 to +0.019) | 3.21 -0.02 | 1.78 -0.02 |
| 0.85 | chat | 0.02 | attention, free | +0.31% (-0.03 to +0.65) | 0.97 -0.049 (-0.117 to +0.018) | 3.22 -0.05 | 1.80 -0.03 |
| 0.85 | chat | 0.02 | bends | +0.21% (-0.06 to +0.48) | 0.95 -0.030 (-0.078 to +0.018) | 3.17 -0.01 | 1.77 -0.02 |
| 0.85 | chat | 0.05 | attention | +0.20% (+0.01 to +0.39) | 0.96 +0.006 (-0.035 to +0.047) | 3.21 +0.07 | 1.78 -0.02 |
| 0.85 | chat | 0.05 | attention, free | +0.25% (+0.02 to +0.48) | 0.97 -0.004 (-0.053 to +0.045) | 3.22 +0.04 | 1.80 -0.05 |
| 0.85 | chat | 0.05 | bends | +0.12% (-0.05 to +0.29) | 0.95 +0.013 (-0.025 to +0.051) | 3.17 +0.09 | 1.77 -0.03 |
| 0.85 | long | 0.02 | attention | +0.00% (-0.00 to +0.01) | 0.16 +0.001 (-0.001 to +0.003) | 0.34 +0.03 | 0.26 -0.02 |
| 0.85 | long | 0.02 | attention, free | +0.00% (-0.00 to +0.01) | 0.16 +0.001 (-0.001 to +0.003) | 0.35 +0.02 | 0.26 -0.01 |
| 0.85 | long | 0.02 | bends | +0.00% (-0.00 to +0.00) | 0.16 +0.001 (-0.001 to +0.003) | 0.35 +0.02 | 0.25 -0.01 |
| 0.85 | long | 0.05 | attention | +0.00% (-0.00 to +0.01) | 0.16 +0.004 (-0.004 to +0.012) | 0.34 +0.07 | 0.26 -0.01 |
| 0.85 | long | 0.05 | attention, free | +0.00% (-0.00 to +0.01) | 0.16 +0.004 (-0.004 to +0.012) | 0.35 +0.06 | 0.26 -0.01 |
| 0.85 | long | 0.05 | bends | +0.00% (-0.00 to +0.00) | 0.16 +0.004 (-0.004 to +0.012) | 0.35 +0.06 | 0.25 -0.00 |
| 1.0 | chat | 0.02 | attention | +1.05% (+0.63 to +1.47) | 3.21 -0.295 (-0.470 to -0.120) | 8.23 -0.57 | 2.11 -0.34 |
| 1.0 | chat | 0.02 | attention, free | +1.26% (+0.74 to +1.78) | 3.25 -0.354 (-0.558 to -0.151) | 8.34 -0.70 | 2.06 -0.28 |
| 1.0 | chat | 0.02 | bends | +1.01% (+0.58 to +1.44) | 3.15 -0.259 (-0.420 to -0.098) | 8.13 -0.53 | 2.04 -0.27 |
| 1.0 | chat | 0.05 | attention | +0.69% (+0.30 to +1.08) | 3.21 -0.076 (-0.202 to +0.050) | 8.23 -0.20 | 2.11 -0.36 |
| 1.0 | chat | 0.05 | attention, free | +0.86% (+0.43 to +1.30) | 3.25 -0.145 (-0.302 to +0.013) | 8.34 -0.34 | 2.06 -0.37 |
| 1.0 | chat | 0.05 | bends | +0.66% (+0.30 to +1.02) | 3.15 -0.046 (-0.162 to +0.070) | 8.13 -0.13 | 2.04 -0.26 |
| 1.0 | long | 0.02 | attention | +0.08% (+0.00 to +0.17) | 0.20 +0.009 (+0.001 to +0.017) | 0.79 +0.06 | 0.49 -0.16 |
| 1.0 | long | 0.02 | attention, free | +0.09% (+0.01 to +0.17) | 0.20 +0.008 (+0.001 to +0.016) | 0.82 +0.05 | 0.49 -0.15 |
| 1.0 | long | 0.02 | bends | +0.06% (+0.00 to +0.12) | 0.19 +0.010 (+0.001 to +0.020) | 0.79 +0.06 | 0.47 -0.16 |
| 1.0 | long | 0.05 | attention | +0.07% (-0.00 to +0.14) | 0.20 +0.036 (+0.008 to +0.064) | 0.79 +0.32 | 0.49 -0.21 |
| 1.0 | long | 0.05 | attention, free | +0.08% (+0.01 to +0.16) | 0.20 +0.034 (+0.006 to +0.061) | 0.82 +0.26 | 0.49 -0.20 |
| 1.0 | long | 0.05 | bends | +0.05% (-0.01 to +0.11) | 0.19 +0.038 (+0.008 to +0.067) | 0.79 +0.32 | 0.47 -0.19 |
| 1.1 | chat | 0.02 | attention | +1.20% (+0.80 to +1.59) | 6.90 -0.525 (-0.697 to -0.354) | 14.22 -0.90 | 2.49 -0.41 |
| 1.1 | chat | 0.02 | attention, free | +1.45% (+1.02 to +1.89) | 7.02 -0.687 (-0.883 to -0.492) | 14.48 -1.23 | 2.46 -0.39 |
| 1.1 | chat | 0.02 | bends | +1.11% (+0.72 to +1.49) | 6.80 -0.473 (-0.628 to -0.318) | 14.06 -0.83 | 2.47 -0.41 |
| 1.1 | chat | 0.05 | attention | +1.14% (+0.68 to +1.60) | 6.90 -0.164 (-0.291 to -0.036) | 14.22 -0.28 | 2.49 -0.74 |
| 1.1 | chat | 0.05 | attention, free | +1.35% (+0.86 to +1.84) | 7.02 -0.330 (-0.488 to -0.171) | 14.48 -0.62 | 2.46 -0.72 |
| 1.1 | chat | 0.05 | bends | +1.01% (+0.54 to +1.49) | 6.80 -0.122 (-0.243 to -0.001) | 14.06 -0.20 | 2.47 -0.73 |
| 1.1 | long | 0.02 | attention | +0.46% (+0.15 to +0.77) | 0.50 -0.006 (-0.036 to +0.024) | 2.30 +0.43 | 1.54 -0.62 |
| 1.1 | long | 0.02 | attention, free | +0.55% (+0.17 to +0.92) | 0.52 -0.019 (-0.063 to +0.024) | 2.36 +0.37 | 1.56 -0.64 |
| 1.1 | long | 0.02 | bends | +0.31% (+0.09 to +0.53) | 0.47 +0.012 (-0.008 to +0.032) | 2.19 +0.52 | 1.48 -0.57 |
| 1.1 | long | 0.05 | attention | +0.46% (+0.15 to +0.77) | 0.50 +0.110 (+0.057 to +0.163) | 2.30 +1.04 | 1.54 -0.98 |
| 1.1 | long | 0.05 | attention, free | +0.56% (+0.18 to +0.93) | 0.52 +0.093 (+0.043 to +0.144) | 2.36 +0.96 | 1.56 -1.02 |
| 1.1 | long | 0.05 | bends | +0.29% (+0.09 to +0.49) | 0.47 +0.130 (+0.070 to +0.190) | 2.19 +1.14 | 1.48 -0.93 |
| 1.2 | chat | 0.02 | attention | +1.97% (+1.47 to +2.48) | 12.19 -0.892 (-1.067 to -0.717) | 22.53 -1.49 | 2.49 -0.68 |
| 1.2 | chat | 0.02 | attention, free | +2.30% (+1.73 to +2.86) | 12.35 -1.084 (-1.300 to -0.867) | 22.80 -1.81 | 2.60 -0.83 |
| 1.2 | chat | 0.02 | bends | +1.75% (+1.28 to +2.22) | 12.05 -0.814 (-0.982 to -0.646) | 22.35 -1.39 | 2.43 -0.65 |
| 1.2 | chat | 0.05 | attention | +1.77% (+1.20 to +2.34) | 12.19 -0.374 (-0.518 to -0.229) | 22.53 -0.97 | 2.49 -0.71 |
| 1.2 | chat | 0.05 | attention, free | +2.17% (+1.56 to +2.77) | 12.35 -0.590 (-0.779 to -0.401) | 22.80 -1.26 | 2.60 -0.84 |
| 1.2 | chat | 0.05 | bends | +1.63% (+1.07 to +2.19) | 12.05 -0.299 (-0.444 to -0.154) | 22.35 -0.87 | 2.43 -0.69 |
| 1.2 | long | 0.02 | attention | +1.58% (+1.05 to +2.11) | 1.92 -0.198 (-0.355 to -0.041) | 7.16 -0.36 | 3.37 -0.77 |
| 1.2 | long | 0.02 | attention, free | +1.88% (+1.26 to +2.50) | 2.01 -0.271 (-0.459 to -0.082) | 7.43 -0.50 | 3.49 -0.86 |
| 1.2 | long | 0.02 | bends | +1.21% (+0.80 to +1.62) | 1.80 -0.107 (-0.222 to +0.007) | 6.80 -0.02 | 3.31 -0.64 |
| 1.2 | long | 0.05 | attention | +1.81% (+1.17 to +2.44) | 1.92 +0.079 (-0.065 to +0.223) | 7.16 +0.79 | 3.37 -2.04 |
| 1.2 | long | 0.05 | attention, free | +2.15% (+1.43 to +2.87) | 2.01 -0.000 (-0.164 to +0.163) | 7.43 +0.59 | 3.49 -2.21 |
| 1.2 | long | 0.05 | bends | +1.32% (+0.85 to +1.80) | 1.80 +0.198 (+0.104 to +0.293) | 6.80 +1.08 | 3.31 -2.08 |
