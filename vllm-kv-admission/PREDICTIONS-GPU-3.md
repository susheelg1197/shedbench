# Third GPU round: predictions, written 2026-12-27 03:13 before any run of it
Why: the paper gives advice on a 2% watermark, a tuned request limit and requests of equal length, but has timed none of them.
Setup: engine, model, pool and card as before (Tesla T4, Qwen2.5-1.5B-Instruct, vLLM 2b62252d plus PR #66680 at 9766401f, 32,768 tokens, synchronous, prefix caching off, one burst). Three seeds or windows, order of settings rotated. max_tokens is the exact length. 45 runs.
- Settings on short, long and chat lengths (128 requests): default, watermark 0.02, watermark 0.05, max_num_seqs=24. The value 24 was the best limit on separate chat windows in the CPU round.
- On 64 equal requests (400 prompt, 1,000 answer tokens): default, watermark 0.05, full reservation.

Known before writing: the CPU scheduler's counts for these exact requests (expect_round3.json) and two time fits from the earlier rounds. Modelled change in tokens per second against the default, long fit / chat fit, mean of three:
| | short | long | chat | equal |
|---|---|---|---|---|
| watermark 0.02 | +1.8 / +2.7% | +3.9 / +6.3% | +4.1 / +6.1% | - |
| watermark 0.05 | +1.8 / +3.0% | +3.9 / +7.3% | +3.6 / +6.2% | +1.4 / +2.5% |
| limit 24 | -12.1 / -7.0% | -6.2 / -1.4% | -0.3 / +3.1% | - |
| full, exact | - | - | - | -2.6 / +2.6% |

- W1: preemptions, steps and scheduled tokens equal the CPU scheduler's in all 45 runs. 88%
- W2: on short lengths the limit of 24 is slower than the default on average. 88%
- W3: on short lengths it is at least 5% slower than watermark 0.05 in every run. 82%
- W4: on chat, where it was tuned, the limit is within 5% of watermark 0.05 on average. 65%
- W5: watermark 0.02 is within 2% of watermark 0.05, on average, on each of short, long and chat. 72%
- W6: on equal lengths watermark 0.05 is faster than the default on average. 78%
- W7: on equal lengths full reservation is slower than watermark 0.05 on average. 60%

Consequences fixed now: if W3 fails, the advice against carrying a limit between workloads is weakened to what was measured. If W5 fails with 0.02 behind, the 2% suggestion is dropped; if 0.02 is ahead by over 2% somewhere, the advice names 2-5% instead of 5%. If W7 fails, the paper says that full reservation is the fastest setting for equal lengths.
