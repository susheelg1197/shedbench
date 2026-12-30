# Blocks of 32 and 128 tokens, timed on a CPU server: plan

Written 2026-12-29 18:44, before any of these runs.

**Why.** Our earlier CPU runs used blocks of 32 tokens. vLLM's CPU build uses 128 unless told otherwise. A [replay](../prefix-caching/BLOCK-SIZE.md) with three request sets seemed to show that larger blocks cut the watermark's gain; with eight sets that was within the noise. This is the timed check, and also our first timed 2% watermark at 1.4 times capacity on this machine.

**Runs.** vLLM 0.36.0, Qwen2.5-0.5B-Instruct, GitHub's 4-core Arm machines, chat at 1.4 times capacity, stretched in time as in [STEADY-PLAN.md](STEADY-PLAN.md), prefix caching on. Eight request sets, one job each: default and 2%, each with 1,024 blocks of 32 and 256 blocks of 128, the same 32,768 tokens. 32 runs, four per machine, first setting rotated. Workflow: cpu-block.yml.

**Replay with this machine's clock** (predict_block.py): 2% gains +4.0% (+2.4 to +5.6) with 32 and +3.1% (+0.8 to +5.3) with 128; difference -0.9 points (-3.2 to +1.3).

| | Prediction | Confidence |
|---|---|---|
| E1 | With 128, 2% serves more tokens per second than the default on average | 88% |
| E2 | With 128, the 95% interval over the eight sets lies above zero | 55% |
| E3 | With 32, the mean gain is between 1.5 and 8% | 75% |
| E4 | The difference between the two gains is not clear: its 95% interval includes zero | 80% |
| E5 | 2% stops fewer requests than the default in all 16 pairs | 92% |

**Rules.** A pair counts only if all lengths and token counts agree. With a missing pair nothing is judged until the job is repeated once. If E1 fails, the article says that at this machine's default block size the 2% gain was not found. If E4 fails, the block size is named as a condition wherever we recommend a watermark. The sizes are for this machine, not for a GPU.

**Outcome:** all five held. [Results](results-block/README.md).
