# The bursts with prefix caching on, timed on a T4

Written by make_results.py from [results_bursts.jsonl](results_bursts.jsonl); 2 complete passes, 36 runs. Plan and predictions, dated before the results they judge: [PLAN.md](PLAN.md).

| Workload | Setting | Gain, mean of 3 sets | Each pass | Stops per run | Mean first token, s | Median first token, s | Longest pause, mean of runs, s | Largest pause, s |
|---|---|---|---|---|---|---|---|---|
| chat | default |  |  | 28 | 36.5 | 32.5 | 3.4 | 3.9 |
| chat | 2% | +1.8% | +1.1, +2.5 | 4 | 35.7 | 31.8 | 4.0 | 4.3 |
| chat | 5% | +1.2% | +0.5, +1.9 | 1 | 36.1 | 32.0 | 2.7 | 3.1 |
| long | default |  |  | 85 | 25.4 | 14.6 | 8.8 | 12.2 |
| long | 2% | +3.0% | +3.1, +2.9 | 23 | 24.8 | 16.6 | 7.6 | 10.8 |
| long | 5% | +2.5% | +2.5, +2.5 | 5 | 25.3 | 18.0 | 6.6 | 9.7 |

**Against the watermark:** on long answers the median first token came later, and on chat 2% made the longest pause longer in all six pairs of runs. In one chat pair (set 0, pass 1) both watermarks lost about 2%; the same default run differed by 4.2% between the passes, more than the chat gain. The plan counts a gain when both pass means are above zero; by the stricter rule that the 95% interval must exclude zero, only long answers gain.

**Reading the rows:** this session's card was 2 to 4% slower than the one of the caching-off runs, so compare gains, not seconds, across the two. `recomputed_pct` also counts tokens found again in the cache; without those the default repeated 21% (long answers) and 6% (chat) of the needed tokens. Asynchronous scheduling was off. Each setting had an engine start of its own.

## Second clock (held_clock.py), long answers

- Both mean gains between 1.5 and 6%: HELD
- Every default run within 5% of its forecast range: HELD (largest distance 1.4%)

The same run in the two passes, each with an engine start of its own, differed by 0.5% on average and at most 4.2%.

## Output of judge_bursts.py

complete passes: [1, 2] | runs: 36 | differ from the replay: none


| Burst | Pass | Seconds: default | 2% | 5% | Gain 2% | Gain 5% | By the recorded steps: 2% | 5% |
|---|---|---|---|---|---|---|---|---|
| chat-0 | 1 | 76.5 | 78.4 | 78.2 | -2.3% | -2.1% | +0.1% | +0.1% |
| chat-0 | 2 | 79.7 | 78.3 | 78.0 | +1.8% | +2.2% | +0.1% | +0.1% |
| chat-1 | 1 | 110.7 | 107.1 | 109.0 | +3.4% | +1.6% | +2.9% | -0.3% |
| chat-1 | 2 | 110.3 | 106.9 | 108.9 | +3.2% | +1.3% | +2.9% | -0.3% |
| chat-2 | 1 | 98.9 | 96.8 | 96.8 | +2.2% | +2.1% | +0.4% | +0.4% |
| chat-2 | 2 | 98.7 | 96.3 | 96.5 | +2.5% | +2.3% | +0.4% | +0.4% |
| long-0 | 1 | 138.9 | 135.1 | 135.2 | +2.8% | +2.7% | +2.5% | +2.4% |
| long-0 | 2 | 138.5 | 135.1 | 134.6 | +2.5% | +2.9% | +2.5% | +2.4% |
| long-1 | 1 | 110.9 | 107.2 | 108.5 | +3.5% | +2.3% | +2.2% | +1.0% |
| long-1 | 2 | 110.3 | 107.3 | 108.3 | +2.8% | +1.8% | +2.2% | +1.0% |
| long-2 | 1 | 133.8 | 129.7 | 130.4 | +3.1% | +2.6% | +2.7% | +1.8% |
| long-2 | 2 | 133.5 | 129.2 | 129.8 | +3.3% | +2.9% | +2.7% | +1.8% |
chat wm0.02: mean +1.8%, sets -0.3, +3.3, +2.4, 95% interval -2.8 to +6.4
chat wm0.05: mean +1.2%, sets +0.0, +1.4, +2.2, 95% interval -1.6 to +4.0
long wm0.02: mean +3.0%, sets +2.7, +3.1, +3.2, 95% interval +2.2 to +3.8
long wm0.05: mean +2.5%, sets +2.8, +2.0, +2.7, 95% interval +1.5 to +3.6
chat wm0.02: mean of each pass +1.1, +2.5: GAINS in both passes
chat wm0.05: mean of each pass +0.5, +1.9: GAINS in both passes
long wm0.02: mean of each pass +3.1, +2.9: GAINS in both passes
long wm0.05: mean of each pass +2.5, +2.5: GAINS in both passes
B1 HELD | B2 HELD | B3 HELD | B4 HELD | B5 HELD
