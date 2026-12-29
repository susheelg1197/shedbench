# vLLM's asynchronous scheduling and the watermark: results

**Priced again on Dec 29, 2026 with the full step costs** (cached context and a fuller memory cost time, [held_clock.py](../prefix-caching/held_clock.py); script `held_async.py`; modelled time, prefix caching on, 36 request sets, three forms of the model). Asynchronous scheduling moved no mean gain by more than 0.1 points. With both of vLLM's defaults on, a 2% watermark gained **1.8 to 2.3% on chat and 3.1 to 4.6% on long answers**, 5% gained 1.8 to 2.4 and 3.3 to 5.2%, and reserving the exact length changed chat by -0.5 to 0.0% and lost 7.6 to 9.3% on long answers. These replace the caching-on rows of both older tables below, which left those costs out and were too low.

| Workload | Setting | Form | Gain, async off | async on (vLLM's default) |
|---|---|---|---|---|
| chat | wm0.02 | attention | +2.0% (+1.7 to +2.3) | +2.0% (+1.7 to +2.3) |
| chat | wm0.02 | attention, free | +2.4% (+2.0 to +2.7) | +2.3% (+1.9 to +2.6) |
| chat | wm0.02 | bends | +1.9% (+1.6 to +2.2) | +1.8% (+1.5 to +2.2) |
| chat | wm0.05 | attention | +2.0% (+1.7 to +2.4) | +2.0% (+1.6 to +2.3) |
| chat | wm0.05 | attention, free | +2.4% (+2.1 to +2.8) | +2.4% (+2.0 to +2.8) |
| chat | wm0.05 | bends | +1.9% (+1.6 to +2.3) | +1.8% (+1.5 to +2.2) |
| chat | full | attention | -0.3% (-0.7 to +0.0) | -0.4% (-0.7 to -0.0) |
| chat | full | attention, free | +0.1% (-0.3 to +0.4) | -0.0% (-0.4 to +0.4) |
| chat | full | bends | -0.4% (-0.8 to -0.1) | -0.5% (-0.9 to -0.2) |
| long | wm0.02 | attention | +4.1% (+3.9 to +4.2) | +4.0% (+3.8 to +4.1) |
| long | wm0.02 | attention, free | +4.7% (+4.5 to +4.9) | +4.6% (+4.5 to +4.8) |
| long | wm0.02 | bends | +3.1% (+3.0 to +3.2) | +3.1% (+2.9 to +3.2) |
| long | wm0.05 | attention | +4.4% (+4.1 to +4.6) | +4.4% (+4.2 to +4.6) |
| long | wm0.05 | attention, free | +5.2% (+4.9 to +5.4) | +5.2% (+5.0 to +5.4) |
| long | wm0.05 | bends | +3.3% (+3.0 to +3.5) | +3.3% (+3.1 to +3.5) |
| long | full | attention | -8.4% (-9.0 to -7.8) | -8.3% (-8.9 to -7.8) |
| long | full | attention, free | -7.7% (-8.3 to -7.1) | -7.6% (-8.2 to -7.1) |
| long | full | bends | -9.4% (-10.0 to -8.8) | -9.3% (-9.9 to -8.8) |


**Repeated on Dec 29, 2026 with step times read off the T4's records** ([STAIRS.md](../prefix-caching/STAIRS.md), `replay_stairs.py`). The finding stays: asynchronous scheduling moved the mean gain by at most 0.08 points with caching on and 0.54 with caching off. The gains themselves change. With both defaults on, 2% gained **1.1% on chat and 2.5% on long answers**, 5% gained 0.4 and 2.1%, and reserving the exact length lost 2.6 and 13.9%. F4 (same order of settings) now fails with caching off on chat, where 2% and 5% are 0.1 points apart. These numbers replaced the older ones further down; the caching-on rows are in turn replaced by the table above:

| Workload | Caching | Setting | Stops, async off / on | Modelled tokens/s against the default, async off | async on | Difference |
|---|---|---|---|---|---|---|
| chat | off | default | 25.0 / 24.2 | - | - | +0.00 |
| chat | off | wm0.02 | 4.0 / 4.0 | +6.8% (+6.1 to +7.5) | +6.3% (+5.5 to +7.0) | -0.54 |
| chat | off | wm0.05 | 0.8 / 0.7 | +6.7% (+5.8 to +7.5) | +6.2% (+5.3 to +7.0) | -0.49 |
| chat | off | full | 0.0 / 0.0 | +3.6% (+2.7 to +4.4) | +3.1% (+2.3 to +3.9) | -0.48 |
| chat | on | default | 25.0 / 24.2 | - | - | +0.00 |
| chat | on | wm0.02 | 4.0 / 4.0 | +1.1% (+0.8 to +1.4) | +1.1% (+0.8 to +1.3) | -0.08 |
| chat | on | wm0.05 | 0.8 / 0.7 | +0.4% (-0.0 to +0.8) | +0.4% (+0.0 to +0.8) | +0.03 |
| chat | on | full | 0.0 / 0.0 | -2.6% (-3.0 to -2.3) | -2.6% (-3.0 to -2.3) | +0.03 |
| long | off | default | 78.8 / 79.4 | - | - | +0.00 |
| long | off | wm0.02 | 19.9 / 21.0 | +4.9% (+4.7 to +5.2) | +4.9% (+4.7 to +5.1) | -0.07 |
| long | off | wm0.05 | 4.1 / 4.0 | +4.9% (+4.6 to +5.2) | +4.9% (+4.6 to +5.2) | +0.01 |
| long | off | full | 0.0 / 0.0 | -11.5% (-12.4 to -10.7) | -11.5% (-12.3 to -10.6) | +0.07 |
| long | on | default | 78.8 / 79.4 | - | - | +0.00 |
| long | on | wm0.02 | 19.9 / 21.0 | +2.6% (+2.5 to +2.7) | +2.5% (+2.4 to +2.7) | -0.06 |
| long | on | wm0.05 | 4.1 / 4.0 | +2.1% (+1.8 to +2.3) | +2.1% (+1.8 to +2.4) | -0.00 |
| long | on | full | 0.0 / 0.0 | -13.9% (-14.8 to -13.1) | -13.9% (-14.7 to -13.1) | +0.06 |

## First version, straight-line clock
1,152 replays, four of four predictions held ([PREDICTIONS.md](PREDICTIONS.md), published first). vLLM's scheduler, no model; modelled time with the T4's step costs.

**In short.** Asynchronous scheduling, a vLLM default that nearly all our tests had switched off, hardly changes what a watermark is worth. With prefix caching on it moved the mean gain by at most 0.05 points, with caching off by at most 0.43. With both defaults on, a 2% watermark gained 1.5% on chat and 2.0% on long answers in bursts; reserving the exact length lost 0.3 and 8.1%.

Bursts of 128 requests, 32,768-token cache, 36 separate request sets per workload, 95% intervals.

| Workload | Caching | Setting | Stops, async off / on | Modelled tokens/s against the default, async off | async on | Difference |
|---|---|---|---|---|---|---|
| chat | off | default | 25.0 / 24.2 | - | - | +0.00 |
| chat | off | wm0.02 | 4.0 / 4.0 | +6.0% (+5.5 to +6.6) | +5.7% (+5.1 to +6.2) | -0.36 |
| chat | off | wm0.05 | 0.8 / 0.7 | +6.6% (+6.0 to +7.2) | +6.2% (+5.6 to +6.8) | -0.43 |
| chat | off | full | 0.0 / 0.0 | +4.7% (+4.1 to +5.3) | +4.3% (+3.7 to +4.9) | -0.43 |
| chat | on | default | 25.0 / 24.2 | - | - | +0.00 |
| chat | on | wm0.02 | 4.0 / 4.0 | +1.5% (+1.3 to +1.7) | +1.5% (+1.3 to +1.7) | -0.02 |
| chat | on | wm0.05 | 0.8 / 0.7 | +1.6% (+1.3 to +1.8) | +1.6% (+1.3 to +1.8) | -0.04 |
| chat | on | full | 0.0 / 0.0 | -0.3% (-0.5 to -0.0) | -0.3% (-0.6 to -0.0) | -0.04 |
| long | off | default | 78.8 / 79.4 | - | - | +0.00 |
| long | off | wm0.02 | 19.9 / 21.0 | +3.8% (+3.7 to +4.0) | +3.8% (+3.6 to +3.9) | -0.06 |
| long | off | wm0.05 | 4.1 / 4.0 | +4.1% (+3.9 to +4.3) | +4.1% (+3.9 to +4.3) | +0.00 |
| long | off | full | 0.0 / 0.0 | -6.2% (-6.8 to -5.7) | -6.2% (-6.7 to -5.6) | +0.04 |
| long | on | default | 78.8 / 79.4 | - | - | +0.00 |
| long | on | wm0.02 | 19.9 / 21.0 | +2.1% (+2.0 to +2.2) | +2.0% (+1.9 to +2.1) | -0.05 |
| long | on | wm0.05 | 4.1 / 4.0 | +2.0% (+1.9 to +2.2) | +2.0% (+1.9 to +2.2) | +0.00 |
| long | on | full | 0.0 / 0.0 | -8.1% (-8.7 to -7.6) | -8.1% (-8.6 to -7.6) | +0.04 |

- F1 held   [-0.02, -0.05]
- F2 held   [-0.04, 0.0]
- F3 held   [1.3, 1.93]
- F4 held   [['wm0.05', 'wm0.02', 'full', 'default'], ['wm0.05', 'wm0.02', 'default', 'full']]

**How close the replay is.** With asynchronous scheduling off, 24 of 24 published runs came out equal. With it on, the default on the one chat burst that was timed on the T4 gives 14 stops and 13,418 repeated tokens; measured were 14 and 13,419.

**No timed test yet.** vLLM 0.36.0's CPU build turns asynchronous scheduling off whatever the setting (tried on December 28, 2026), so the timed test announced in the predictions needs a GPU. It is planned for the next free one.

**Limits.** Both kinds of scheduling use the same step costs here. What asynchronous scheduling saves by itself, by preparing the next step while the GPU works, is not in these numbers. Two steps in flight (the default depth), one model size, one cache size, bursts only.

Rebuild: `python gpu/async/judge.py gpu/async/runs.json`
