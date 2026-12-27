# GPU check on real chat lengths: predictions, written 2026-12-26 23:55 before any GPU run on this data
Setup: as in the first GPU run (Tesla T4, Qwen2.5-1.5B-Instruct, vLLM 2b62252d plus PR #66680 at 9766401f, 32,768-token pool, synchronous, prefix caching off, burst), but prompt and output lengths come from Azure's 2023 conversation trace: the first 256, 192 or 128 requests of three windows, prompts over 3,000 tokens left out so that prompt plus cap fits the engine's 4,096 limit. Token ids are random. "4x" now means one shared cap of 1,000.
Known before writing: the CPU scheduler's steps and tokens for these exact requests, and a step-time fit from the first run's warm-up (22.8 ms per step + 0.531 ms per running request + 0.201 ms per prompt token). That model gives, for 192 requests: watermark +5.6%, full at the exact cap +1.6%, full at cap 1,000 -16.7% in tokens per second; in steps -3.3%, -11.5%, -40.1%.
- V1: preemptions, steps and scheduled tokens equal the CPU scheduler's in all 18 runs. 90%
- V2: watermark 0.05 beats the default on average at both caps. 85%
- V3: full at cap 1,000 is at least 10% slower than the default in every run. 85%
- V4: full at the exact cap is within 4% of the default on average, faster or slower. 75%
- V5: it is not slower than the default on average. 55%
- V6: watermark 0.05 beats full at the exact cap on average. 80%
Consequence fixed now: if V4 holds, the paper may no longer say that an exact cap costs throughput on real traffic; it must say this depends on how long answers are next to prompts. If V3 fails with less than a 5% loss, the advice against reserving a loose cap is dropped for chat traffic.
