# On a GPU: the default against a 2% watermark, with vLLM as it ships
Written December 28, 2026, 21:38 (US Eastern), before any of these runs.

Every timed GPU run so far had prefix caching off, and all but one chat burst per setting had asynchronous scheduling off. vLLM ships with both on. The replay says that asynchronous scheduling hardly matters for the gain ([results](../RESULTS.md)). The CPU build turns it off, so only a GPU can time it.

**Runs.** The notebook, engine, card type (T4) and request sets of ../../steady; chat and long answers at 1.4 times the default's estimated capacity, seeds 0 to 2; default and `--watermark 0.02`, both features on; 12 runs in 6 engine starts, first setting alternating, about 40 minutes. The cache is emptied before each run. Code: gpu_async.py. test_meter.py runs its counting around vLLM's real asynchronous scheduler, with a made-up model: lengths, stops and token counts agree in 8 of 8 runs.

**Known.** With caching on and synchronous scheduling, the replay gives the 2% watermark +2.4% on chat (+4.5, +2.7, +0.2) and +2.6% on long answers (+3.1, +1.6, +3.0). It ran low against the GPU with caching off.

| | Prediction | Confidence |
|---|---|---|
| D1 | Chat: 2% serves more tokens per second than the default on average | 80% |
| D2 | Long answers: the same | 80% |
| D3 | 2% is ahead in at least 5 of the 6 pairs | 62% |
| D4 | Both mean gains are between 0 and 9% | 68% |
| D5 | 2% stops fewer requests than the default in all 6 pairs | 95% |
| D6 | No mean first token more than 10% later with 2%, average per workload | 75% |

**Consequences.** Three pairs per workload cannot settle a gain of 2 to 3%: whatever comes out, all six numbers are printed with their intervals. If both means are at or below zero, the proposal to change vLLM's default is not posted. If one is, the proposal says so in its first paragraph. A run counts only if answer lengths, stop counts and token counts agree. A workload with a missing run is not judged.

## Changed December 29, 18:32, before any of these runs

Two more of our settings were not vLLM's defaults: blocks of 16 tokens (default 64) and 8,192 tokens per step (default 2,048 on a card this size). A [replay](../../prefix-caching/BLOCK-SIZE.md) says the block size matters for steady chat. So these 12 runs now use 512 blocks of 64, the same 32,768 tokens of cache, and 2,048 tokens per step. The runs in cell 8b keep the old settings, so that they compare with the earlier ones; the difference between the two therefore has several causes.

**Known now.** Recorded step times, synchronous scheduling, these settings: +1.5% on chat (+0.9, +2.4, +1.2) and +3.9% on long answers (+3.8, +3.3, +4.5). With blocks of 16 and 8,192 tokens the same replay gives +4.2 and +3.8%.

D1 to D6 and the consequences stay as written; only the confidence changes: D1 72%, D2 88%, D3 65%, D4 75%, D5 93%, D6 75%.

**Added the same evening, still before any run:** over eight chat sets the replay gives +1.2% (0.3 to 2.0) at these settings. Three timed sets cannot settle a gain of that size; they are reported as they come.
