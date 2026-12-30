# A watermark at the settings `vllm serve` uses on a CPU, timed over eight request sets per workload

2026-12-29 20:14. [Plan and predictions](../SHIPPED-PLAN.md), published before the runs: 5 of 6 held. Run 52647654899, 64 runs on GitHub's 4-core Arm machines, vLLM 0.36.0, Qwen2.5-0.5B-Instruct, the arrival times of our GPU runs at 1.4 times capacity, stretched for this slower machine (3.0 times for chat, 2.8 for long answers). Blocks of 128 tokens, 2,048 tokens per step, at most 128 running requests, prefix caching on. The cache of 32,768 tokens is our choice, to create the shortage a larger model meets. Gains are against the mean of two default runs on the same machine.

| Workload | Setting | Tokens/s | Gain in each set | Mean (95% interval) | Requests stopped | Median first token, change | Longest pause, mean |
|---|---|---|---|---|---|---|---|
| chat | default (mean of two runs) | 117.3 | | | 312 | 77.8 s | 5.1 s |
| chat | 0.02 | 121.4 | +6.3, +4.8, +3.5, +2.5, +3.1, +3.5, +3.6, -0.1 | +3.4% (+1.9 to +4.9) | 31 | -7.9 s (-11.8 to -4.1) | 3.8 s |
| chat | 0.05 | 121.2 | +6.0, +1.6, +3.4, +5.2, +3.5, +1.2, +3.8, +1.1 | +3.2% (+1.7 to +4.7) | 1 | -6.5 s (-8.7 to -4.4) | 2.8 s |
| long | default (mean of two runs) | 192.8 | | | 644 | 51.3 s | 18.6 s |
| long | 0.02 | 207.7 | +10.7, +6.2, +15.5, +2.7, +10.4, +4.4, +6.5, +5.4 | +7.7% (+4.2 to +11.2) | 198 | -10.6 s (-18.5 to -2.7) | 16.7 s |
| long | 0.05 | 212.0 | +11.9, +8.7, +13.2, +5.9, +13.6, +7.5, +8.9, +9.8 | +9.9% (+7.7 to +12.2) | 28 | -11.3 s (-17.4 to -5.2) | 10.1 s |

The same default run twice differed by 1.3% on average, at most 4.3%. In the measured window the arriving requests asked for 1.34 times (chat) and 1.37 times (long answers) the tokens the default server produced, so the queue grew in every setting. Recomputed tokens, as a share of the needed work: 18% by default, 1% with 2% and 0% with 5% on chat; 42, 12 and 2% on long answers.

- Chat: a gain from a 2% watermark was found at these settings.
- Long answers: a gain from a 2% watermark was found at these settings.
- Long answers: 5% was better than 2% here. The general advice stays 0.02, with 0.05 if requests are still being stopped.

| | Prediction | Confidence | Result | |
|---|---|---|---|---|
| F1 | Chat, 2%: the interval lies above zero | 80% | from +1.9 | held |
| F2 | Long answers, 2%: the interval lies above zero | 95% | from +4.2 | held |
| F3 | Long answers, 2%: mean gain between 4 and 9% | 80% | +7.7% | held |
| F4 | Long answers, 5%: mean gain between 6 and 12% | 80% | +9.9% | held |
| F5 | Long answers: 5% gains more than 2%, interval above zero | 70% | +2.2 points, +0.5 to +3.9 | held |
| F6 | The same default run twice differs by at most 3% in all 16 sets | 65% | at most 4.3% | **missed** |

**What this does not show.** A small model on a small CPU server, and two kinds of traffic. The size of a gain does not carry over to a GPU. The sets of each workload are windows of one trace; the second and third chat sets share about three quarters of their requests.

[Rows](shipped.jsonl), [judge's output](judged.txt), [packages](packages.txt). Rebuild: `python ../judge_shipped.py shipped.jsonl`.
