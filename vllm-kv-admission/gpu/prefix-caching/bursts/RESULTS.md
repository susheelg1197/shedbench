# The bursts with prefix caching on, timed on a T4

Written by make_results.py from [results_bursts.jsonl](results_bursts.jsonl); 1 complete pass, 18 runs. Plan and predictions, dated before the results they judge: [PLAN.md](PLAN.md).

| Workload | Setting | Gain, mean of 3 sets | Each pass | Stops per run | Mean first token, s | Longest pause, s |
|---|---|---|---|---|---|---|
| chat | default |  |  | 28 | 36.3 | 3.6 |
| chat | 2% | +1.1% | +1.1 | 4 | 35.7 | 4.3 |
| chat | 5% | +0.5% | +0.5 | 1 | 36.1 | 3.1 |
| long | default |  |  | 85 | 25.4 | 12.2 |
| long | 2% | +3.1% | +3.1 | 23 | 24.8 | 10.7 |
| long | 5% | +2.5% | +2.5 | 5 | 25.4 | 9.7 |

## Second clock (held_clock.py), long answers

- Both mean gains between 1.5 and 6%: HELD (one pass only)
- Every default run within 5% of its forecast range: HELD (largest distance 1.4%)

## Output of judge_bursts.py

complete passes: [1] | runs: 18 | differ from the replay: none


| Burst | Pass | Seconds: default | 2% | 5% | Gain 2% | Gain 5% | By the recorded steps: 2% | 5% |
|---|---|---|---|---|---|---|---|---|
| chat-0 | 1 | 76.5 | 78.4 | 78.2 | -2.3% | -2.1% | +0.1% | +0.1% |
| chat-1 | 1 | 110.7 | 107.1 | 109.0 | +3.4% | +1.6% | +2.9% | -0.3% |
| chat-2 | 1 | 98.9 | 96.8 | 96.8 | +2.2% | +2.1% | +0.4% | +0.4% |
| long-0 | 1 | 138.9 | 135.1 | 135.2 | +2.8% | +2.7% | +2.5% | +2.4% |
| long-1 | 1 | 110.9 | 107.2 | 108.5 | +3.5% | +2.3% | +2.2% | +1.0% |
| long-2 | 1 | 133.8 | 129.7 | 130.4 | +3.1% | +2.6% | +2.7% | +1.8% |
chat wm0.02: mean +1.1%, sets -2.3, +3.4, +2.2, 95% interval -6.4 to +8.6
chat wm0.05: mean +0.5%, sets -2.1, +1.6, +2.1, 95% interval -5.3 to +6.3
long wm0.02: mean +3.1%, sets +2.8, +3.5, +3.1, 95% interval +2.3 to +4.0
long wm0.05: mean +2.5%, sets +2.7, +2.3, +2.6, 95% interval +1.9 to +3.1
chat wm0.02: mean of each pass +1.1: one pass only, UNDECIDED
chat wm0.05: mean of each pass +0.5: one pass only, UNDECIDED
long wm0.02: mean of each pass +3.1: one pass only, UNDECIDED
long wm0.05: mean of each pass +2.5: one pass only, UNDECIDED
B1 HELD | B2 HELD | B3 HELD | B4 HELD | B5 HELD
