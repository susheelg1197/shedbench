# GPU check: predictions, written 2026-12-26 18:07 before any GPU run
Notebook: papers/paper5/gpu/admission_gpu.ipynb. Question: does the ranking of the admission settings hold in seconds?

**Setup.** Free T4, vLLM main 2b62252d (0.36.0rc1.dev647) plus the Python change of PR #66680 at 9766401f, Qwen2.5-1.5B-Instruct in fp16. Heavy-tailed burst, same generator and seeds 0-2 as round 1. 2,048 blocks of 16 tokens, prefix caching off, synchronous scheduling (as in the CPU runs). Settings: default, watermark 0.05, full reservation; caps 1x (exact) and 4x (2,048 for every request). 18 runs. The warm-up picks 256, 192 or 128 requests per run by time only.

**In steps, already known** from vLLM's scheduler on CPU with this exact setup, mean of seeds 0-2, tokens per step against the default:

| Requests | watermark 0.05 | full 1x | full 4x |
|---|---|---|---|
| 256 | -2.3% | -27.1% | -57.1% |
| 192 | -1.5% | -24.0% | -55.5% |
| 128 | -3.6% | -26.5% | -53.5% |

**Why seconds can differ.** The default recomputes about 37% more tokens. Full reservation avoids that but takes more steps. At an exact cap the two are equal in time when computing one prompt token costs about 1.6-2.7% of the time of one decode step. My guess for a T4 is about 1% (0.12 ms against 12 ms), so full loses, but by less than in steps. That guess is not measured.

| | Prediction, output tokens per second | Probability |
|---|---|---|
| G1 | Preemptions, steps and scheduled tokens equal the CPU scheduler's in all 18 runs | 85% |
| G2 | Full at 4x is at least 25% slower than the default in every run | 88% |
| G3 | Watermark 0.05 is faster than the default on average at both caps (guess: +5 to +15%). In steps it was slightly worse, so these two swap places | 85% |
| G4 | Full at 1x is slower than the default on average (guess: -3 to -10%) | 68% |
| G5 | That loss is smaller in seconds than in steps | 92% |
| G6 | Watermark 0.05 beats full at 1x in every run | 85% |
| G7 | Runs with the same schedule (default and watermark, 1x against 4x) differ by at most 3% in every pair | 60% |

**Kill rules**
- Full at 1x is faster than the default in all 3 runs: the claim "an exact cap does not fix it" fails in seconds. Drop it from the paper, or limit it to steps in the title and abstract.
- Full at 4x is not slower than the default on average: the main table does not carry over to seconds. Stop paper 5 in its present form.
- If G4 misses without a kill, report "no clear difference at an exact cap".
- If G3 holds, the paper must say that the watermark is better than the default in seconds, not that it has a small cost.

**Not judged:** any run with a wrong output length or a ledger that does not balance (it is repeated), an incomplete set of 18, and the extra asynchronous runs (one each, no prediction).

**Limits set in advance:** one GPU, one small model, one pool size, a burst only, synthetic lengths. A larger model has a different cost per prompt token, so the exact-cap result may not carry over.
