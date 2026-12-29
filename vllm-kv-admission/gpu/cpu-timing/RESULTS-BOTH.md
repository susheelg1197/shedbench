# A request limit and the watermark together: timed on the CPU build

96 runs, vLLM 0.36.0, prefix caching on, ordinary server. Plan and predictions, published before any of them: [LIMIT-AND-WATERMARK.md](LIMIT-AND-WATERMARK.md). Judge: judge_both.py.

**In short:** with a request limit that is a little too high, adding a 5% watermark gained 4.8% more on long answers. On chat it gained 1.6% more, where three request sets cannot rule out zero. Both together did as well as 5% alone within about 3 points either way. So once the watermark was on, a limit somewhat too high did no measurable harm and added nothing.

All four predictions held. B1 to B3 are about means: the intervals below are wider. One limit per workload was tested, 8 above the best one we had timed, on a CPU build with a 0.5B model (23 of 24 jobs on the same processor type). A limit that is too low was not tested; the watermark cannot repair that.

| Workload | Setting | Gain over the default | 95% interval (3 sets) | Mean first token | Stops (three sets) |
|---|---|---|---|---|---|
| chat | default | |  | 113.6 s | 17, 48, 30 |
| chat | limit 32 | **+2.4%** | +0.8 to +4.1% | 110.8 s | 5, 36, 13 |
| chat | limit 32 and 5% | **+4.1%** | -0.5 to +8.6% | 109.7 s | 2, 2, 1 |
| chat | 5% | **+4.2%** | +1.1 to +7.3% | 109.1 s | 0, 1, 0 |
| long answers | default | |  | 94.4 s | 85, 82, 82 |
| long answers | limit 40 | **+3.4%** | -1.3 to +8.1% | 91.4 s | 45, 43, 47 |
| long answers | limit 40 and 5% | **+8.4%** | +5.1 to +11.6% | 90.3 s | 3, 1, 0 |
| long answers | 5% | **+8.1%** | +7.4 to +8.8% | 88.9 s | 6, 5, 6 |

| Comparison | Gain | Three sets | 95% interval |
|---|---|---|---|
| chat: both over the limit alone | +1.6% | +0.3, +2.3, +2.2 | -1.3 to +4.5% |
| chat: both over 5% alone | -0.1% | -0.8, +0.4, +0.1 | -1.6 to +1.4% |
| long: both over the limit alone | +4.8% | +5.6, +4.5, +4.4 | +3.2 to +6.5% |
| long: both over 5% alone | +0.3% | -0.9, +0.3, +1.4 | -2.6 to +3.1% |

| | Prediction | Outcome |
|---|---|---|
| B1 | Adding 5% to the limit gains at least 1% on chat and 3% on long answers | held |
| B2 | Both together are within 1% of 5% alone on both workloads | held |
| B3 | Both together beat the limit alone in all six sets | held |
| B4 | Stops, steps and scheduled tokens equal the replay in all 96 runs | held |
