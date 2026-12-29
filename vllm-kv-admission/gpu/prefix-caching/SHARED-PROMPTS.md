# Shared system prompts, prefix caching on

**Replaced on Dec 29, 2026 by [STAIRS.md](STAIRS.md)**, which reads the time of each step off the GPU's own records. With caching on it gives 2 to 4% on long answers and 0 to 2% on chat, less than this page.

Written 2026-12-28 07:06 before any of these runs. Same bursts of 128 requests and the same pool of 32,768 tokens as the timed ones. The first S tokens of every prompt are the same (S = 0, 256, 512; at least 16 tokens stay different), and lengths do not change. Modelled seconds with the costs matched to the GPU (SENSITIVITY.md). 3 request sets.
- W1 (70%): the 5% watermark's mean gain stays positive in all six cells.
- W2 (60%): with S = 512 it is smaller than with S = 0 on both workloads, because shared blocks are stored once and there is less memory pressure.
- W3 (75%): the default stops fewer requests with S = 512 than with S = 0 on both workloads.
Consequence: if W1 fails, the article says that with shared prompts a watermark may not help.

| Workload | Shared tokens | Default stops | Default, tokens computed / needed | Watermark 2% | Watermark 5% | Full, exact limit |
|---|---|---|---|---|---|---|
| long | 0 | 85 | 1.21 | +2.6% (+2.5, +2.4, +2.8) | +2.6% (+3.0, +2.1, +2.7) | -7.9% (-9.8, -7.0, -6.9) |
| long | 256 | 105 | 0.95 | +2.4% (+1.9, +3.0, +2.1) | +3.2% (+3.0, +4.3, +2.5) | -9.1% (-11.7, -5.8, -9.7) |
| long | 512 | 0 | 0.53 | +0.0% (+0.0, +0.0, +0.0) | +0.0% (+0.0, +0.0, +0.0) | -12.8% (-16.7, -6.3, -15.5) |
| chat | 0 | 28 | 1.06 | +1.8% (+0.8, +2.8, +1.7) | +1.5% (+1.2, +1.3, +2.0) | -0.4% (-0.6, -0.4, -0.3) |
| chat | 256 | 28 | 0.86 | +1.0% (+1.0, +1.9, +0.1) | +1.8% (+2.3, +3.7, -0.5) | -0.1% (+0.1, +1.3, -1.8) |
| chat | 512 | 45 | 0.72 | +2.7% (+4.0, +1.7, +2.4) | +3.3% (+3.4, +3.4, +3.0) | +0.0% (-0.2, -1.2, +1.5) |

**All three predictions missed.**
- W1: positive in five of the six cells. With 512 shared tokens the long-answer burst fits in memory (its peak is at most 26,400 of 32,768 tokens if all requests start together), nothing is stopped, and the watermark changes nothing.
- W2: smaller on long answers, larger on chat (+1.5% to +3.3%).
- W3: fewer stops on long answers (85 to 0), more on chat (28 to 45).

**Reading:** shared prompts help only if they end the memory shortage. Where requests are still stopped, the modelled gain of a 5% watermark stays at 1.5 to 3.3%. One single run lost 0.5%.
