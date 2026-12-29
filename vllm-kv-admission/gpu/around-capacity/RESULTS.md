# What a small watermark costs near capacity: results
864 of 864 planned replays. vLLM's scheduler with prefix caching on, seconds from a clock fitted to a Tesla T4. No model ran and no GPU, so these are decisions of the real scheduler with modelled times. Plan and predictions, published before the runs: [PREDICTIONS.md](PREDICTIONS.md).

**In short.** A 2% watermark cost no throughput on average at any load from 0.85 to 1.2 times capacity. Its one average cost is a slightly later first token on long answers: 0.015 s later at 1.0 (8% of a 0.18 s wait) and 0.039 s at 1.1 (6%). The slowest requests feel it more: the 99th percentile there rose by 0.17 s (from 0.7) at 1.0 and 0.36 s (from 2.9) at 1.1. No prediction was made for that. A 5% watermark costs more there: 0.06 s (33%) at 1.0 and 0.20 s (32%) at 1.1. On chat 2% made the first token sooner from 1.0 on.

| | Prediction | Confidence given | Outcome |
|---|---|---|---|
| N1 | At 0.85, 2% changes the served tokens by at most 0.3% on average | 92% | held |
| N2 | At 0.85, 2% makes the mean first token at most 3% later | 75% | held |
| N3 | At 1.0 and 1.1, 2% does not serve more than 0.3% fewer tokens on average | 82% | held |
| N4 | At 1.0, 2% makes the mean first token at most 5% later | 60% | **failed**: 8.3% later on long answers (5.2% sooner on chat) |
| N5 | At 1.2, 2% serves more tokens, 95% interval above zero | 62% | held |
| N6 | At 1.0, 5% delays the mean first token more than 2% does | 72% | held |

## The judge's table
36 request sets per workload. Changes are the watermark minus the default on the same requests, with 95% intervals.

| Load | Workload | Watermark | Sets with stops: default, watermark | Stops per set | Same schedule | Tokens/s | Mean first token, s | Median first token, s | Longest pause, s |
|---|---|---|---|---|---|---|---|---|---|
| 0.85 | chat | 0.02 | 10, 2 of 36 | 2.1, 0.1 | 23 of 36 | +0.06% (-0.05 to +0.17) | 0.64 -0.010 (-0.037 to +0.017) | 0.47 -0.008 | 1.07 -0.04 |
| 0.85 | chat | 0.05 | 10, 0 of 36 | 2.1, 0.0 | 20 of 36 | +0.07% (-0.05 to +0.20) | 0.64 +0.023 (-0.001 to +0.047) | 0.47 +0.012 | 1.07 -0.04 |
| 0.85 | long | 0.02 | 1, 0 of 36 | 0.1, 0.0 | 35 of 36 | -0.00% (-0.00 to +0.00) | 0.14 +0.001 (-0.001 to +0.004) | 0.13 +0.000 | 0.20 -0.02 |
| 0.85 | long | 0.05 | 1, 0 of 36 | 0.1, 0.0 | 35 of 36 | -0.00% (-0.00 to +0.00) | 0.14 +0.005 (-0.005 to +0.016) | 0.13 +0.000 | 0.20 -0.02 |
| 1.0 | chat | 0.02 | 29, 14 of 36 | 10.7, 0.6 | 2 of 36 | +0.70% (+0.44 to +0.97) | 2.46 -0.128 (-0.201 to -0.055) | 1.97 -0.101 | 1.63 -0.47 |
| 1.0 | chat | 0.05 | 29, 0 of 36 | 10.7, 0.0 | 2 of 36 | +0.62% (+0.34 to +0.89) | 2.46 +0.042 (+0.004 to +0.079) | 1.97 +0.076 | 1.63 -0.58 |
| 1.0 | long | 0.02 | 7, 5 of 36 | 1.7, 0.4 | 27 of 36 | +0.06% (-0.00 to +0.12) | 0.18 +0.015 (+0.003 to +0.028) | 0.14 +0.000 | 0.48 -0.11 |
| 1.0 | long | 0.05 | 7, 0 of 36 | 1.7, 0.0 | 25 of 36 | +0.05% (-0.00 to +0.11) | 0.18 +0.060 (+0.013 to +0.108) | 0.14 +0.000 | 0.48 -0.25 |
| 1.1 | chat | 0.02 | 36, 18 of 36 | 18.3, 0.9 | 0 of 36 | +1.31% (+0.96 to +1.65) | 6.07 -0.366 (-0.497 to -0.236) | 5.62 -0.348 | 2.27 -0.95 |
| 1.1 | chat | 0.05 | 36, 0 of 36 | 18.3, 0.0 | 0 of 36 | +1.13% (+0.75 to +1.51) | 6.07 -0.007 (-0.106 to +0.091) | 5.62 +0.066 | 2.27 -1.15 |
| 1.1 | long | 0.02 | 22, 18 of 36 | 9.6, 1.8 | 13 of 36 | +0.33% (+0.19 to +0.48) | 0.63 +0.039 (+0.013 to +0.066) | 0.25 +0.019 | 1.58 -0.51 |
| 1.1 | long | 0.05 | 22, 4 of 36 | 9.6, 0.2 | 10 of 36 | +0.33% (+0.17 to +0.50) | 0.63 +0.203 (+0.123 to +0.282) | 0.25 +0.054 | 1.58 -1.13 |
| 1.2 | chat | 0.02 | 36, 24 of 36 | 22.3, 1.6 | 0 of 36 | +1.54% (+1.20 to +1.89) | 11.38 -0.615 (-0.747 to -0.483) | 11.31 -0.661 | 2.40 -1.07 |
| 1.2 | chat | 0.05 | 36, 1 of 36 | 22.3, 0.0 | 0 of 36 | +1.32% (+0.94 to +1.69) | 11.38 -0.168 (-0.280 to -0.056) | 11.31 -0.177 | 2.40 -1.28 |
| 1.2 | long | 0.02 | 35, 30 of 36 | 28.0, 7.0 | 1 of 36 | +1.12% (+0.82 to +1.42) | 2.60 -0.053 (-0.139 to +0.034) | 1.51 +0.234 | 4.10 -1.15 |
| 1.2 | long | 0.05 | 35, 20 of 36 | 28.0, 1.2 | 1 of 36 | +1.24% (+0.92 to +1.56) | 2.60 +0.326 (+0.238 to +0.414) | 1.51 +0.577 | 4.10 -2.30 |

## Limits
- Modelled time. The clock was fitted to bursts with prefix caching off, where its error was up to 8%. Effects of a few hundredths of a second are smaller than anything we could time on a shared machine.
- "Capacity" is the T4's estimate with caching off. With caching on the default carries more, so a load of 1.0 here is a little below what it can really carry.
- All prompts are different, so caching only helps stopped requests. One pool of 32,768 tokens; a larger pool holds back more tokens at the same percentage.
- Single sets vary more than the means: at 2% the served tokens changed by -0.7 to +4.6%.

Rebuild: `python gpu/around-capacity/judge_capacity.py gpu/around-capacity/runs.json`
