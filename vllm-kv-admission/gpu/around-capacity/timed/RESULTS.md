# A 2% watermark with requests that keep arriving, timed: results
96 of 96 planned runs. vLLM 0.36.0, CPU build, Qwen2.5-0.5B-Instruct, prefix caching on, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [PLAN.md](PLAN.md). The sizes are for this machine, not for a GPU, and this test cannot show a cost near capacity.

| | Prediction | Confidence | Outcome |
|---|---|---|---|
| C1 | Long answers, 2%: mean gain in tokens per second between 2 and 8% | 75% | held |
| C2 | Long answers, 2%: 95% interval above zero | 80% | held |
| C3 | Chat, 2%: mean gain at least 1% | 78% | held |
| C4 | Chat, 2%: 95% interval above zero | 62% | held |
| C5 | 2% and 5% within 2 points of each other, both workloads | 72% | held |
| C6 | 2% makes the mean first token sooner on average, both workloads | 85% | held |
| C7 | The default against itself: mean difference at most 1.5%, both workloads | 85% | held |

## What the judge printed
Changes are against the mean of the default's two runs in the same job, with 95% intervals over 12 request sets.
```
96 runs planned, 96 there; missing none; wrong lengths or token counts none; on two processors none
chat: the default against itself +0.4% (-0.5 to +1.4); default 116.4 tokens/s, first token mean 40.4 s, median 39.6 s, stops 24.2
  wm0.02: tokens/s +3.0% (+1.6 to +4.4), sets +0.6, -0.5, +2.6, +1.3, +4.4, +6.3, +0.8, +4.1, +5.9, +4.3, +3.9, +2.1, above zero 11 of 12; first token mean -3.1 s, later in 2; median -3.3 s, later in 2; p99 -6.5 s; longest pause -1.8 s; stops 1.8
  wm0.05: tokens/s +3.1% (+2.0 to +4.2), sets +2.5, +3.6, +3.9, -0.7, +4.4, +4.8, +1.9, +3.1, +5.3, +4.9, +2.7, +0.8, above zero 11 of 12; first token mean -4.2 s, later in 0; median -4.7 s, later in 1; p99 -7.5 s; longest pause -2.0 s; stops 0.2
long: the default against itself +0.7% (-1.1 to +2.5); default 196.3 tokens/s, first token mean 12.5 s, median 8.6 s, stops 34.1
  wm0.02: tokens/s +5.0% (+2.9 to +7.1), sets +1.7, +0.8, +6.2, +5.2, +9.5, +1.5, +4.7, +1.2, +6.4, +8.5, +10.1, +4.1, above zero 12 of 12; first token mean -2.8 s, later in 4; median -1.1 s, later in 5; p99 -7.5 s; longest pause -1.2 s; stops 8.4
  wm0.05: tokens/s +6.4% (+4.1 to +8.8), sets +3.4, +1.6, +9.6, +6.5, +9.7, +3.5, +3.9, +1.5, +7.7, +10.4, +13.2, +6.4, above zero 12 of 12; first token mean -2.7 s, later in 3; median -1.1 s, later in 8; p99 -7.0 s; longest pause -5.0 s; stops 1.4
C1 held   5.02
C2 held   2.94
C3 held   2.97
C4 held   1.59
C5 held   [-0.13, -1.43]
C6 held   [-3.14, -2.81]
C7 held   [0.44, 0.69]
```

Rebuild: `python make_results.py rows.jsonl`
