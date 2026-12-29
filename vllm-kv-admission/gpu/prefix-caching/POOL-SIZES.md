# Other memory sizes, prefix caching on

**Replaced on Dec 29, 2026 by [STAIRS.md](STAIRS.md)**, which reads the time of each step off the GPU's own records. With caching on it gives 2 to 4% on long answers and 0 to 2% on chat, less than this page.

Written 2026-12-28 06:53 before any of these runs. Bursts of 256 requests (twice the timed ones), pools of 1,024, 2,048, 4,096 blocks, long answers and chat, 3 sets each, modelled seconds as in README.md.
- V1 (70%): the mean gain of the better of the two watermarks (2%, 5%) is between 0 and 4% in all six cells.
- V2 (60%): the 5% watermark's mean gain is never negative.
- V3 (65%): the largest gain is in the smallest pool on long answers.
Consequence: if V1 fails, the article's "1 to 3%" is replaced by the range found, and the pool size is named.

| Workload | Pool, tokens | Caching | Default repeats | Watermark 2% | Watermark 5% |
|---|---|---|---|---|---|
| long | 16,384 | off | 44.0% | +2.9% (+2.9, +2.9, +2.8) | +4.2% (+4.6, +4.0, +4.1) |
| long | 16,384 | on | 25.4% | +1.5% (+1.4, +1.6, +1.4) | +1.9% (+2.2, +1.7, +1.8) |
| long | 32,768 | off | 37.4% | +4.9% (+5.1, +4.8, +4.9) | +5.7% (+5.7, +5.3, +6.0) |
| long | 32,768 | on | 22.9% | +2.8% (+2.9, +2.6, +2.9) | +3.1% (+3.2, +2.7, +3.5) |
| long | 65,536 | off | 29.3% | +4.9% (+4.9, +4.6, +5.2) | +5.2% (+5.4, +4.6, +5.6) |
| long | 65,536 | on | 19.5% | +3.0% (+3.2, +2.5, +3.1) | +3.2% (+3.6, +2.5, +3.4) |
| chat | 16,384 | off | 25.6% | +6.4% (+4.8, +7.3, +7.1) | +7.7% (+5.5, +9.1, +8.7) |
| chat | 16,384 | on | 6.8% | +1.3% (+0.8, +1.6, +1.6) | +1.2% (+0.6, +1.7, +1.4) |
| chat | 32,768 | off | 18.8% | +7.1% (+6.8, +8.8, +5.8) | +7.3% (+6.4, +9.5, +6.0) |
| chat | 32,768 | on | 6.0% | +1.9% (+1.5, +2.3, +2.0) | +1.7% (+1.1, +2.1, +1.8) |
| chat | 65,536 | off | 18.0% | +7.8% (+7.8, +7.6, +8.0) | +8.4% (+7.7, +8.6, +8.8) |
| chat | 65,536 | on | 7.1% | +2.7% (+2.9, +2.5, +2.8) | +3.0% (+2.8, +3.1, +3.2) |

V1 and V2 held: 1.3 to 3.0% for the 2% watermark, 1.2 to 3.2% for 5%, positive in every run. V3 missed: the smallest pool did not gain the most.
