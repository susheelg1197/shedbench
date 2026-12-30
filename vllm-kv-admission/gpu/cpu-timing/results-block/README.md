# A 2% watermark at the CPU build's default block size, timed over eight request sets

2026-12-29 19:21. [Plan and predictions](../BLOCK-PLAN.md), published before the runs: all five held. Run 52639483624, 32 runs on GitHub's 4-core Arm machines, vLLM 0.36.0, Qwen2.5-0.5B-Instruct, chat at 1.4 times capacity, prefix caching on, a cache of 32,768 tokens. Output tokens per second over the same 225 seconds of each run.

| Blocks of | Default, tokens/s | 2%, tokens/s | Gain in each set | Mean (95% interval) | Requests stopped, default / 2% |
|---|---|---|---|---|---|
| 32 (our earlier runs) | 118.3 | 121.5 | +3.4, +7.9, +0.6, +1.5, +2.2, +2.5, +0.8, +2.2 | **+2.6%** (0.7 to 4.6) | 375 / 26 |
| 128 (this build's default) | 119.8 | 123.4 | +4.8, +4.2, +2.9, +3.1, +4.2, 0.0, +2.5, +1.2 | **+2.9%** (1.5 to 4.2) | 341 / 30 |

- The difference between the two gains is +0.2 points (-1.7 to +2.1), so the block size did not visibly change the answer.
- Recomputed tokens fell from 18% to 1% of the needed work with either block size.
- With blocks of 128, the median first token in that window came after 64.9 s instead of 72.0 s (the server is overloaded, so the queue grows either way), and the longest pause inside an answer fell from 5.6 to 5.1 s on average.
- The replay had expected +4.0% and +3.1%.

**What this does not show.** A small model on a small CPU server, and one kind of traffic. The size of the gain does not carry over to a GPU. The eight sets are windows of one trace. The second and third share about three quarters of their requests; without the third, blocks of 128 give 2.8% (1.2 to 4.5) and blocks of 32 2.9% (0.8 to 5.1). The others share few.

[Rows](block.jsonl), [judge's output](judged.txt), [packages](packages.txt). Rebuild: `bash ../collect_block.sh 52639483624` while GitHub keeps the run's files, or `python ../judge_block.py block.jsonl`.
