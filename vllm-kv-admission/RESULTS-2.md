# Second round: 600 runs, 2026-12-26 17:35
Same scheduler (vLLM PR #66680 at 9766401f19), rules, length mixes and 5 seeds as round 1. Burst with pools of 1,024 and 4,096 blocks; steady arrivals at load 0.7 and 1.1 with 2,048 blocks. Prefix caching off. Full table: round2_table.md.

| Prediction | Stated | Result |
|---|---|---|
| Q1 watermark 0.05 cuts recomputed tokens by at least 80% at both pool sizes | 70% | Held: 81, 98, 99.6, 88% (the smallest is close to the line) |
| Q2 its cost is larger at the half pool, and at most 8% | 65% | **Missed**: slightly smaller at the half pool (-3.9 / -2.4% against -4.2 / -2.8%). The 8% limit held (worst seed -4.8%) |
| Q3 full reservation at an exact cap loses at least 15% on the heavy mix | 75% | Held: -32.5% and -27.1% |
| Q4 that loss is smaller with the double pool | 60% | Held |
| Q5 at load 0.7 all rules are within 3% of the default except full at 16x | 65% | **Missed**: full also loses 5.7% (heavy, exact cap), 44% and 17% (4x), and the 25% fraction loses 44% and 17% at 16x |
| Q6 order at load 1.1, 4x cap | 75% | Held in both mixes |
| Q7 watermark 0.05 leaves over 10% recomputation in a half-pool cell | 35% | Did not happen: 8.9% at most |

New: even when the server is not overloaded (load 0.7), reserving the full max_tokens at 4x the typical length costs 17-44% of tokens per step. At that load the default recomputes about 1% or less, so there is almost nothing to save.
Open when this round was written: seconds instead of steps (since done: [RESULTS-GPU](RESULTS-GPU.md)), real traces (since done: [RESULTS-TRACE](RESULTS-TRACE.md)), prefix caching in this round.
