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

# Requests that keep arriving, on 12 other request sets
Written 2026-12-29 05:19, before any steady GPU run with caching on. Same clock, prefix caching on, 1.4 times the default's capacity, 12 sets per workload; the chat sets are windows of the Azure trace that overlap neither each other nor the timed ones. Script: [held_steady_more.py](held_steady_more.py).

- **Long answers:** 2% gained 4.3 to 6.5%, 5% gained 4.9 to 7.6%, ahead in 12 of 12 sets, and the first token came 0.8 to 2.2 s sooner. Reserving the exact length lost 10 to 12% and delayed it by about 16 s.
- **Chat:** 2% gained 1.2 to 1.6% and lost in 1 or 2 of 12 sets; 5% gained 0.8 to 1.1% and lost in 3 or 4. First tokens came about 1 s sooner. Reservation: no clear change in tokens per second.
- **What it means for the timed runs to come.** Three sets per workload can settle the long answers. They cannot settle chat: with a gain near 1% a losing set among three is to be expected.

| Workload | Form | Setting | Tokens/s against the default (95% interval) | Sets slower | Mean first token, change (95% interval) |
|---|---|---|---|---|---|
| long | attention | wm0.02 | +5.5% (+4.7 to +6.3) | 0 of 12 | -1.8 s (-2.4 to -1.3) |
| long | attention, free | wm0.02 | +6.5% (+5.5 to +7.6) | 0 of 12 | -2.2 s (-2.8 to -1.6) |
| long | bends | wm0.02 | +4.3% (+3.5 to +5.0) | 0 of 12 | -1.3 s (-1.7 to -0.9) |
| long | attention | wm0.05 | +6.4% (+5.6 to +7.3) | 0 of 12 | -1.4 s (-1.9 to -0.9) |
| long | attention, free | wm0.05 | +7.6% (+6.5 to +8.8) | 0 of 12 | -1.9 s (-2.5 to -1.3) |
| long | bends | wm0.05 | +4.9% (+4.2 to +5.6) | 0 of 12 | -0.8 s (-1.1 to -0.4) |
| long | attention | full | -10.9% (-12.2 to -9.7) | 12 of 12 | +16.3 s (+14.9 to +17.6) |
| long | attention, free | full | -9.9% (-11.2 to -8.6) | 12 of 12 | +15.8 s (+14.4 to +17.2) |
| long | bends | full | -12.1% (-13.3 to -10.9) | 12 of 12 | +16.9 s (+15.5 to +18.3) |
| chat | attention | wm0.02 | +1.4% (+0.6 to +2.1) | 1 of 12 | -1.1 s (-1.5 to -0.7) |
| chat | attention, free | wm0.02 | +1.6% (+0.8 to +2.4) | 1 of 12 | -1.4 s (-1.8 to -0.9) |
| chat | bends | wm0.02 | +1.2% (+0.4 to +1.9) | 2 of 12 | -1.0 s (-1.5 to -0.6) |
| chat | attention | wm0.05 | +0.9% (+0.0 to +1.8) | 4 of 12 | -0.6 s (-0.9 to -0.2) |
| chat | attention, free | wm0.05 | +1.1% (+0.2 to +2.1) | 3 of 12 | -0.8 s (-1.2 to -0.4) |
| chat | bends | wm0.05 | +0.8% (-0.1 to +1.6) | 4 of 12 | -0.5 s (-0.8 to -0.1) |
| chat | attention | full | -0.7% (-1.8 to +0.5) | 7 of 12 | +1.7 s (+1.3 to +2.1) |
| chat | attention, free | full | -0.4% (-1.6 to +0.7) | 7 of 12 | +1.5 s (+1.1 to +1.9) |
| chat | bends | full | -0.8% (-1.9 to +0.4) | 6 of 12 | +1.8 s (+1.4 to +2.2) |
