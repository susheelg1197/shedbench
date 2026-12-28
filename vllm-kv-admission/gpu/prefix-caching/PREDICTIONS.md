# The timed bursts again with prefix caching on: predictions, written 2026-12-28 06:39 before any of these runs

**Why.** All GPU runs had prefix caching off, but vLLM turns it on by default. With it on, a stopped request can find some of its own blocks again and repeat less work, so there is less for a watermark to save.

**Known before writing.** Round 1 (other bursts, 512 requests, CPU): stops and tokens per step did not change with caching on; the default's repeated work fell from about 37% to 25.6% (heavy) and to 4.5% (short).

**Setup.** vLLM's scheduler at 9766401f19 on a CPU, the exact requests of the timed bursts (128 requests, long answers and chat, 3 sets each), 2,048 blocks. Every prompt is different, so all reuse comes from stopped requests. Seconds are modelled as a x steps + b x output tokens + c x other computed tokens, with the constants already fitted to the GPU runs with caching off (long 15.78, 1.021, 0.156; chat 15.38, 1.205, 0.287 ms). No GPU is used. The model does not include the cost of hashing and looking up blocks.

| | Prediction | Probability |
|---|---|---|
| P1 | The default's stops change by less than 10% on both workloads (mean of 3) | 80% |
| P2 | The default still repeats at least half as much work as with caching off, on both | 70% |
| P3 | In modelled seconds the 5% watermark still beats the default on both workloads, by less than with caching off | 75% |
| P4 | That gain on long answers is between 1% and 4.5% | 60% |
| P5 | Exact reservation on chat is less than 2% ahead of the default | 60% |

**Fixed consequence.** If P3 fails because the gain is zero or negative on a workload, the article's advice is limited to servers with prefix caching off for that workload. Whatever happens, the article must give the repeated work with caching on, not only say that caching was off.

# Part 2, steady arrivals, written 2026-12-28 06:40 after the burst part and before any of these runs
Same scheduler with a modelled clock (gpu/steady/cpu_clock.py), the exact steady request sets, loads 1.0 and 1.4, default, watermark 2% and 5%, exact reservation, 3 seeds.
| | Prediction | Probability |
|---|---|---|
| Q1 | Chat at 1.4: the 5% watermark serves more tokens than the default with caching on, by less than half of the modelled gain with caching off (means) | 70% |
| Q2 | Long answers at 1.4: its gain with caching on is above 1% on average | 65% |
| Q3 | Chat at 1.4: exact reservation is within 3% of the default with caching on | 55% |
