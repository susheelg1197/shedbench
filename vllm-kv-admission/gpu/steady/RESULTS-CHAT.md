# Steady arrivals on the GPU: chat half (December 28, 2026)

**Note, December 29, 2026:** these runs used cache blocks of 16 tokens and 8,192 tokens per step; vLLM's defaults are 64 and, on a card this size, 2,048. The three request sets here are also favourable ones: in a replay over eight sets with caching off, the 2% watermark gained 11.0% (these three: 17.6%), and 8.5% with blocks of 64 ([details](../prefix-caching/BLOCK-SIZE.md)). The measured gain is probably higher than a longer test would show.

33 runs on a free Tesla T4, predictions in PREDICTIONS.md published before the runs. The long-answer half is not finished and is not judged here.

| Load | Setting | Tokens/s | Change in each run | 95% interval | Mean first token | Longest pause |
|---|---|---|---|---|---|---|
| 0.85 | Default | 297 | | | 0.6 s | 1.6 s |
| | Watermark 5% | 299 | +0.3, +2.3, -0.8% | -3.3 to +4.4% | 0.7 s | 1.8 s |
| | Full, exact limit | 298 | 0.0, +1.3, -0.2% | -1.6 to +2.4% | 0.9 s | 1.5 s |
| 1.0 | Default | 312 | | | 2.8 s | 2.1 s |
| | Watermark 2% | 332 | +0.9, +13.6, +4.3% | -10.1 to +22.6% | 1.8 s | 1.7 s |
| | Watermark 5% | 329 | +0.1, +12.5, +4.1% | -10.2 to +21.4% | 2.1 s | 1.6 s |
| | Full, exact limit | 324 | -0.1, +11.7, -0.4% | -13.4 to +20.9% | 2.9 s | 1.8 s |
| 1.4 | Default | 322 | | | at least 25.9 s | 3.0 s |
| | Watermark 2% | 372 | +17.0, +9.9, +19.4% | +3.2 to +27.7% | at least 19.2 s | 1.7 s |
| | Watermark 5% | 370 | +16.3, +8.4, +20.8% | -0.4 to +30.7% | at least 19.7 s | 1.7 s |
| | Full, exact limit | 365 | +13.7, +7.4, +19.3% | -1.2 to +28.2% | at least 22.3 s | 1.6 s |

## Predictions
- S1a the default's queue grows by 10 or more in every run above saturation: HELD (+27.0 +43.0 +33.0)
- S1b the default's queue at the end of the window is at most 5 near saturation: HELD (2.0)
- S2 below: watermark 5% within 1% of the default, served tokens: HELD (+0.3 +2.3 -0.8%)
- S3 below: watermark 5% does not improve the mean first token by 0.2 s: HELD (-0.0 +0.0 +0.2 s)
- S4 near: watermark 5% within 3% of the default, served tokens: MISSED (+0.1 +12.5 +4.1%)
- S5 near: watermark 5% has a shorter longest pause: HELD (-0.0 -1.5 -0.0 s)
- S6 above: watermark 5% faster than the default in every run: HELD (+16.3 +8.4 +20.8%)
- S7 above: watermark 5% at least 4% faster on average: HELD (+15.1%)
- S8 above: watermark 2% within 2% of 5%: HELD (+0.6 +1.4 -1.2%)
- S9 above: full reservation faster than the default: HELD (+13.7 +7.4 +19.3%)
- S10 above: full reservation slower than watermark 5%: HELD (-2.2 -0.9 -1.2%)
- S12 below: watermark 5% has a later p99 first token than the default: HELD (-0.0 -0.1 +2.2 s)
- S13: not judged yet. All 33 runs pass the length, stop-count and token checks. The step-by-step comparison with the CPU scheduler is equal for the 22 runs of seeds 0 and 1; the step traces of seed 2 are not downloaded yet.

## What this says
- At 0.85 of capacity no setting changed the served tokens by more than 1% on average.
- At 1.4, all three alternatives beat the default in every run. By the rule fixed beforehand (the 95% interval must exclude zero), only the 2% watermark counts as faster.
- At 1.0 the gain comes mainly from one run.

## Limits
- One small model, one old card, one pool size, three runs per setting.
- Two of the three request sets overlap in the trace: 82 of 267 requests at 1.4 and 16 of 201 at 1.0. We noticed this after the runs. Five extra runs with separate sets (extra/PLAN.md) are planned and not run yet.
- `results/chat.jsonl` is the notebook's own results file. The 11 rows of seed 2 (marked `source`) were read from the notebook page because the download failed; they carry 9 significant digits.

Rebuild the table: `python article_table.py results/chat.jsonl chat`
