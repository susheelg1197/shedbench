# Block size: 64 tokens, vLLM's default, against our 16

Written 2026-12-29 18:17, before any of these runs. Script: block_size.sh.

vLLM raised its default block size from 16 to 64 tokens on November 5, 2026 ([#63231](https://github.com/vllm-project/vllm/pull/63231)). Our GPU runs set 16 and our CPU runs 32, and the pages did not say that 16 is no longer the default. With 64, the same cache of 32,768 tokens has 512 blocks instead of 2,048. Each running request leaves about 32 tokens of its last block unused instead of 8, so the cache is a few percent smaller in practice, and a stopped request finds only whole blocks of 64 again.

Recorded step times of the T4, three request sets per cell, bursts and steady load 1.4.
- B1 (70%): with caching on, the 5% watermark's mean gain stays between -0.5 and 5% on all four workloads.
- B2 (60%): with caching on, no mean gain of the 2% or 5% watermark moves by more than 1.5 points against blocks of 16.
- B3 (65%): with caching off, the gains stay at least 3% on all four.
Consequence: if B1 or B2 fails, the article names the block size as a limit. Either way it states ours.
