# The settings `vllm serve` uses on a CPU, timed: plan

Written 2026-12-29 19:30, before any of these runs.

**Why.** Our earlier CPU runs changed three settings from what vLLM 0.36.0 uses when nothing is set. This test changes only the watermark and the size of the cache.

| Setting | Earlier runs | `vllm serve` on a CPU, and here |
|---|---|---|
| Tokens in a block | 32 (128 in [the last test](BLOCK-PLAN.md)) | 128 |
| Tokens per step | 8,192 | 2,048 |
| Requests running at once, at most | 256 | 128 |
| Prefix caching | on | on |
| Asynchronous scheduling | off | off (this build always turns it off) |

The cache holds 32,768 tokens, set by hand to create the shortage a larger model meets.

**Runs.** Qwen2.5-0.5B-Instruct on GitHub's 4-core Arm machines, 1.4 times capacity, stretched in time as in [STEADY-PLAN.md](STEADY-PLAN.md). Chat and long answers, eight request sets each, one job per set: the default twice, 2% and 5%, first setting rotated. 64 runs. Workflow: cpu-shipped.yml. Gains are against the mean of the two default runs.

**Replay with this machine's clock** (predict_shipped.py), gain over eight sets:

| | 2% | 5% |
|---|---|---|
| Chat | +3.1% (0.7 to 5.6) | +2.8% (0.6 to 5.1) |
| Long answers | +6.8% (5.8 to 7.8) | +9.6% (7.9 to 11.3) |

| | Prediction | Confidence |
|---|---|---|
| F1 | Chat, 2%: the 95% interval lies above zero | 80% |
| F2 | Long answers, 2%: the 95% interval lies above zero | 95% |
| F3 | Long answers, 2%: the mean gain is between 4 and 9% | 80% |
| F4 | Long answers, 5%: the mean gain is between 6 and 12% | 80% |
| F5 | Long answers: 5% gains more than 2%, and the interval of the difference lies above zero | 70% |
| F6 | The same default run twice differs by at most 3% in all 16 sets | 65% |

**Outcome, December 29, 2026:** all 64 runs finished and counted. F1 to F5 held; F6 missed, the same default run twice differed by up to 4.3% in one set. [Results](results-shipped/README.md).

**Rules.** A run counts only if all lengths and token counts agree. With a missing run nothing is judged until its job is repeated once. If F1 or F2 fails, every page that recommends a watermark says that at shipped settings the gain was not found for that workload. If F5 holds, the advice for long answers says that 5% was better than 2% here. The change in the median first token and the longest pause are reported either way. A CPU server's sizes do not carry over to a GPU. The second and third chat sets share about three quarters of their requests.
