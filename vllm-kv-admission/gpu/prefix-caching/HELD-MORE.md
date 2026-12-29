# Shared prompts and other cache sizes, with the full step costs
Written 2026-12-29 05:14. Prefix caching on, bursts of 128 requests, 15 request sets per row, change in modelled tokens per second against vLLM's default; smallest and largest set in brackets. Clock: [held_clock.py](held_clock.py), fitted on T4 steps recorded with a 32,768-token cache; script: [held_more.py](held_more.py). No predictions were written for it. No GPU run had another cache size or shared prompts.

- **No average loss in any row.** 2% gained 1.2 to 2.8% on chat and 1.5 to 4.6% on long answers over cache sizes from 16,384 to 65,536 tokens; 5% gained 1.2 to 3.0 and 1.8 to 5.2%.
- Single sets do lose: on chat up to 0.3% with 2% and 0.7% with 5%.
- **5% beats 2% where the cache is small** and answers are long (16,384 tokens: +2.8 to 4.4 against +1.9 to 2.9%). Elsewhere the two are close.
- Sharing the first 256 prompt tokens: 1.9 to 6.2% (2%) and 2.5 to 7.8% (5%). Sharing 512: 3.2 to 4.7% on chat; nothing on long answers, where the burst then fits in memory and no request is stopped.
- **Weak spot.** In the largest cache more requests run at once than in most recorded steps, so those rows rest on an extended curve.

| Workload | Shared tokens | Cache, tokens | Form | 2% | 5% |
|---|---|---|---|---|---|
| long | 0 | 32,768 | attention | +4.0% (+3.4 to +4.6) | +4.5% (+3.5 to +5.7) |
| long | 0 | 32,768 | attention, free | +4.6% (+4.1 to +5.1) | +5.2% (+4.2 to +6.4) |
| long | 0 | 32,768 | bends | +3.0% (+2.5 to +3.8) | +3.3% (+2.2 to +4.6) |
| long | 256 | 32,768 | attention | +4.9% (+3.5 to +6.2) | +6.0% (+3.6 to +8.2) |
| long | 256 | 32,768 | attention, free | +6.2% (+4.4 to +7.8) | +7.8% (+4.9 to +10.4) |
| long | 256 | 32,768 | bends | +3.3% (+2.2 to +4.4) | +4.0% (+1.9 to +5.7) |
| long | 512 | 32,768 | attention | +0.0% (+0.0 to +0.0) | +0.0% (+0.0 to +0.0) |
| long | 512 | 32,768 | attention, free | +0.0% (+0.0 to +0.0) | +0.0% (+0.0 to +0.0) |
| long | 512 | 32,768 | bends | +0.0% (+0.0 to +0.0) | +0.0% (+0.0 to +0.0) |
| long | 0 | 16,384 | attention | +2.5% (+1.9 to +3.1) | +3.8% (+3.1 to +4.9) |
| long | 0 | 16,384 | attention, free | +2.9% (+2.0 to +3.6) | +4.4% (+3.7 to +5.5) |
| long | 0 | 16,384 | bends | +1.9% (+1.3 to +2.4) | +2.8% (+2.0 to +4.0) |
| long | 0 | 24,576 | attention | +3.6% (+3.0 to +4.4) | +4.1% (+2.1 to +5.4) |
| long | 0 | 24,576 | attention, free | +4.2% (+3.5 to +5.1) | +4.9% (+2.9 to +6.3) |
| long | 0 | 24,576 | bends | +2.8% (+2.4 to +3.3) | +3.0% (+1.1 to +4.3) |
| long | 0 | 49,152 | attention | +3.5% (+2.6 to +4.7) | +3.6% (+2.1 to +5.5) |
| long | 0 | 49,152 | attention, free | +4.0% (+3.2 to +5.4) | +4.2% (+2.6 to +6.4) |
| long | 0 | 49,152 | bends | +2.7% (+2.0 to +3.7) | +2.8% (+1.4 to +4.6) |
| long | 0 | 65,536 | attention | +1.8% (+1.0 to +3.2) | +2.1% (+1.3 to +3.5) |
| long | 0 | 65,536 | attention, free | +2.2% (+1.2 to +3.5) | +2.4% (+1.7 to +3.9) |
| long | 0 | 65,536 | bends | +1.5% (+0.9 to +2.6) | +1.8% (+0.9 to +3.0) |
| chat | 0 | 32,768 | attention | +2.4% (+0.9 to +3.5) | +2.1% (+0.5 to +3.1) |
| chat | 0 | 32,768 | attention, free | +2.8% (+1.1 to +4.1) | +2.5% (+0.8 to +3.8) |
| chat | 0 | 32,768 | bends | +2.3% (+0.7 to +3.4) | +1.9% (+0.4 to +2.9) |
| chat | 256 | 32,768 | attention | +2.0% (+0.2 to +3.5) | +2.7% (-0.3 to +4.3) |
| chat | 256 | 32,768 | attention, free | +2.3% (+0.4 to +3.9) | +3.1% (+0.1 to +4.8) |
| chat | 256 | 32,768 | bends | +1.9% (+0.1 to +3.4) | +2.5% (-0.4 to +4.1) |
| chat | 512 | 32,768 | attention | +3.4% (+0.8 to +6.6) | +4.1% (+1.6 to +5.7) |
| chat | 512 | 32,768 | attention, free | +3.8% (+0.9 to +7.2) | +4.7% (+1.7 to +6.4) |
| chat | 512 | 32,768 | bends | +3.2% (+0.6 to +6.3) | +3.9% (+1.3 to +5.4) |
| chat | 0 | 16,384 | attention | +1.3% (-0.2 to +2.9) | +1.3% (-0.2 to +2.9) |
| chat | 0 | 16,384 | attention, free | +1.6% (-0.1 to +3.4) | +1.7% (-0.1 to +3.5) |
| chat | 0 | 16,384 | bends | +1.2% (-0.3 to +2.8) | +1.2% (-0.4 to +2.8) |
| chat | 0 | 24,576 | attention | +1.6% (+0.2 to +2.8) | +1.5% (-0.5 to +3.1) |
| chat | 0 | 24,576 | attention, free | +1.9% (+0.2 to +3.2) | +1.9% (-0.5 to +3.7) |
| chat | 0 | 24,576 | bends | +1.4% (+0.1 to +2.7) | +1.4% (-0.7 to +2.9) |
| chat | 0 | 49,152 | attention | +2.2% (+0.8 to +4.2) | +2.2% (-0.0 to +4.1) |
| chat | 0 | 49,152 | attention, free | +2.6% (+0.9 to +4.6) | +2.6% (+0.3 to +4.8) |
| chat | 0 | 49,152 | bends | +2.1% (+0.8 to +4.1) | +2.1% (-0.1 to +4.0) |
| chat | 0 | 65,536 | attention | +2.3% (+0.1 to +4.3) | +2.7% (+0.5 to +5.5) |
| chat | 0 | 65,536 | attention, free | +2.5% (+0.1 to +4.7) | +3.0% (+0.5 to +6.3) |
| chat | 0 | 65,536 | bends | +2.2% (+0.1 to +4.2) | +2.7% (+0.4 to +5.4) |
