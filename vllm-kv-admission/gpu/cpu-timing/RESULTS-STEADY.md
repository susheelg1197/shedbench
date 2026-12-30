# Steady overload on vLLM's CPU build, prefix caching off and on: results

**Note, December 29, 2026:** blocks of 32 tokens here; vLLM's CPU build uses 128 by default. With this machine's clock, a replay of the same three sets gives the 2% watermark 4.7% with blocks of 32 and 4.6% with 128; a timed check is planned ([plan](BLOCK-PLAN.md)). Timed since then with blocks of 128 over eight sets: 2% gained 2.9% ([results](results-block/README.md)).

96 of 96 planned runs. vLLM 0.36.0, Qwen2.5-0.5B-Instruct, 4 Arm cores, GitHub's shared machines. Plan and consequences: [STEADY-PLAN.md](STEADY-PLAN.md). Prediction, published before the runs: [STEADY-PREDICTED.md](STEADY-PREDICTED.md). The sizes are for this machine, not for a GPU.

| Workload | Caching | Pairs | Mean gain of the 5% watermark | Lowest to highest | Above zero | Replay had predicted |
|---|---|---|---|---|---|---|
| chat | off | 12 | +15.1% | +6.1 to +19.9% | 12 of 12 | +16.4% |
| chat | on | 12 | +5.3% | -0.8 to +8.4% | 11 of 12 | +5.9% |
| long | off | 12 | +18.4% | +14.1 to +25.3% | 12 of 12 | +19.5% |
| long | on | 12 | +9.0% | +2.8 to +15.3% | 12 of 12 | +10.3% |

**Read with care.** The 12 pairs per row are four repetitions of three request sets, not 12 independent samples; chat sets 1 and 2 also share 82 requests. Load means 1.4 times what the default carries with caching off. With caching on the default carries more, so there the overload is milder: about 1.25 to 1.32 times on chat by the replay. With caching on, the token check only bounds the count: it accepts anything from no to full repetition of dropped tokens.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| L1 | Chat, caching on: mean gain between 2 and 10% | 75% | held |
| L2 | Chat, caching on: above zero in at least 9 of 12 pairs | 80% | held |
| L3 | Chat, caching on: smaller mean gain than with caching off | 90% | held |
| L4 | Long answers, caching on: mean gain between 5 and 15% | 70% | held |
| L5 | The replayed mean is within 3 points of the timed one in all four rows | 50% | held |

## What each setting did, means
| Workload | Caching | Setting | Tokens/s | Tokens dropped at stops | Stops | Median first token |
|---|---|---|---|---|---|---|
| chat | off | default | 112.9 | 20,192 | 26 | 67 s |
| chat | off | wm0.05 | 129.7 | 22 | 0 | 44 s |
| chat | on | default | 123.6 | 22,909 | 28 | 51 s |
| chat | on | wm0.05 | 130.1 | 0 | 0 | 43 s |
| long | off | default | 182.9 | 28,577 | 54 | 61 s |
| long | off | wm0.05 | 216.4 | 624 | 1 | 43 s |
| long | on | default | 197.2 | 30,912 | 58 | 52 s |
| long | on | wm0.05 | 215.2 | 480 | 1 | 43 s |

Dropped tokens must be computed again with caching off. With caching on some are found again, so `recomputed_tokens` and `recomputed_pct` in the rows and in steady_predicted.json overstate the repeated work there.

## By processor
The processors did not all run the same sets, so a difference between them may come from the sets.

| Processor | Workload | Sets | Pairs, off and on | Caching off | Caching on |
|---|---|---|---|---|---|
| Neoverse-N2 | chat | 0, 1, 2 | 9, 9 | +16.5% | +5.8% |
| Neoverse-N2 | long | 0, 1, 2 | 9, 9 | +18.8% | +7.9% |
| Neoverse-V3 | chat | 0, 1, 2 | 3, 3 | +10.8% | +4.0% |
| Neoverse-V3 | long | 0, 2 | 3, 3 | +17.3% | +12.5% |

## The judge on chat
```
48 runs planned, 48 there. Missing: none. Wrong lengths or token counts: none
caching off set 0: +11.8, +11.2, +19.3, +6.1%; predicted +18.6%
caching off set 1: +16.8, +19.9, +15.5, +18.8%; predicted +19.2%
caching off set 2: +19.7, +17.0, +15.8, +9.6%; predicted +11.4%
   mean +15.1%, above zero in 12 of 12
caching on  set 0: +4.2, +7.7, +6.7, -0.8%; predicted +6.6%
caching on  set 1: +6.3, +8.4, +6.8, +7.8%; predicted +7.9%
caching on  set 2: +4.2, +5.0, +1.4, +6.4%; predicted +3.4%
   mean +5.3%, above zero in 11 of 12
CONFIRMED: a smaller gain with caching on
```

## The judge on long
```
48 runs planned, 48 there. Missing: none. Wrong lengths or token counts: none
caching off set 0: +21.1, +16.9, +14.4, +25.3%; predicted +23.9%
caching off set 1: +14.6, +16.4, +14.1, +16.1%; predicted +16.4%
caching off set 2: +19.1, +22.7, +20.5, +19.7%; predicted +18.3%
   mean +18.4%, above zero in 12 of 12
caching on  set 0: +10.6, +10.8, +11.4, +11.7%; predicted +13.8%
caching on  set 1: +3.6, +8.4, +2.8, +6.3%; predicted +8.8%
caching on  set 2: +8.2, +9.7, +15.3, +9.6%; predicted +8.3%
   mean +9.0%, above zero in 12 of 12
CONFIRMED: a smaller gain with caching on
```
