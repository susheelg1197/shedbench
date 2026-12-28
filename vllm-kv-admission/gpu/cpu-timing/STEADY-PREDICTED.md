# Steady overload on the CPU machine: the prediction
Written 2026-12-28 13:58, after the burst results and before any steady run. Rules and consequences: [STEADY-PLAN.md](STEADY-PLAN.md).

vLLM's scheduler was replayed with a clock fitted to the 48 burst runs with caching off (ms per step, per one-token part, per other token: 26.8, 2.54, 1.27 on chat; 27.9, 2.34, 1.19 on long answers). By the plan's rule, times are stretched by 3.0 on chat and 2.8 on long answers.

| Workload | Caching | 5% watermark against the default, sets 0, 1, 2 | Mean |
|---|---|---|---|
| Chat | off | +18.6, +19.2, +11.4% | +16.4% |
| Chat | on | +6.6, +7.9, +3.4% | +5.9% |
| Long answers | off | +23.9, +16.4, +18.3% | +19.5% |
| Long answers | on | +13.8, +8.8, +8.3% | +10.3% |

| | Prediction | Probability |
|---|---|---|
| L1 | Chat, caching on: mean gain between 2 and 10% | 75% |
| L2 | Chat, caching on: above zero in at least 9 of 12 pairs | 80% |
| L3 | Chat, caching on: smaller mean gain than with caching off | 90% |
| L4 | Long answers, caching on: mean gain between 5 and 15% | 70% |
| L5 | The replayed mean is within 3 points of the timed one in all four rows | 50% |

**Known before the start.** Two of the three chat sets overlap. The burst jobs landed on two processor types (Neoverse-N2 and the faster V3), so a job on the faster one is loaded less than 1.4 times; the processor is recorded and the results are also split by it. A small change in time changes which requests meet, so single pairs will scatter more than in the bursts.
Tools: predict_steady.py (repeats the published T4 replay with `T4CHECK`), judge_steady.py, cpu-steady.yml.
