# The order of requests, with the T4's recorded step times

Written 2026-12-29 03:48, before the run. RESULTS.md modelled a step as a straight line; [../prefix-caching/STAIRS.md](../prefix-caching/STAIRS.md) says why that was wrong. Same six bursts of 128 requests, prefix caching on, cache of 2,048 blocks of 16 tokens, now priced with the recorded steps. Script: stairs_order.py.

| | Prediction | Probability |
|---|---|---|
| V1 | Long answers, 5% watermark: longest first gains 6 to 14% over the order as sent | 65% |
| V2 | Chat, 5% watermark: longest first gains 1 to 5% | 60% |
| V3 | The old "the 5% watermark gained in all 60 shuffles" no longer holds: on chat it loses in at least 5 of 30 | 75% |
| V4 | Long answers: the 5% watermark gains in at least 25 of 30 shuffles | 70% |
| V5 | Long answers: ten shuffles of one burst differ by more, under 5%, than the watermark gains on average | 85% |

## Result

Modelled, not timed. All five held.

| | Longest first over the order as sent, 5% watermark | 2% over the default, 30 shuffles | 5% over the default, 30 shuffles | Shuffles of one burst differ, under 5%, by |
|---|---|---|---|---|
| Long answers | +12.3% (6.7 to 16.9) | +2.6% (1.5 to 4.1), faster in 30 | +2.5% (0.2 to 4.2), faster in 30 | 9 to 18% |
| Chat | +2.9% (2.2 to 3.3) | +1.0% (-0.5 to 2.9), faster in 28 | +0.2% (-1.7 to 1.5), faster in 16 | 2 to 3% |

V1 held (12.3), V2 held (2.9), V3 held (5% loses in 14 of 30 on chat), V4 held (30 of 30), V5 held.

**Note:** the clock leaves out the cost of cached context, which makes the watermarks' gains on chat 1 to 2 points too low ([STAIRS.md](../prefix-caching/STAIRS.md)). The chat counts of 28 and 16 out of 30 are therefore too pessimistic; the comparison between orders is hardly touched.

**Reading.** On long answers the order of the requests matters several times more than the watermark, but using it needs answer lengths that a server does not know, and it makes short requests wait. On chat 2% did better than 5% in this model. The 30 shuffles reuse three request sets, so they are not 30 independent tests.
