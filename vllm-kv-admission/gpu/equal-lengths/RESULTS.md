# Equal-length requests and a small watermark: results
816 replays, vLLM's scheduler with asynchronous scheduling, no model and no GPU. Six of eight predictions held ([PREDICTIONS.md](PREDICTIONS.md), published first).

The load is ukisaru's, from [vLLM #77219](https://github.com/vllm-project/vllm/issues/77219): 156 requests at once, 2,048 prompt and 64 answer tokens, prefix caching off, on an A10G. Their [step records](https://github.com/ukisaru/tms/tree/main/reports/where-the-time-goes/admit-to-finish) made an exact comparison possible.

**In short**
- **At their larger cache, `--watermark 0.02` gives the same steps, tokens and preemptions as a reservation.** They measured 5.0% less time for their reservation than for the default with that cache. We had named this report as a case that a watermark does not fix. That was wrong for these short answers.
- **At their stock cache it does not help.** 2% has 3 preemptions per pass, the default 1. 5% has none, but runs 12 requests, not 13. Both model 1.0% slower.
- **Over 101 cache sizes, caching off:** 2% removed 93% of the preemptions and saved 1.4% of the modelled time on average; the reservation 1.5%, 5% only 0.9%.
- **With prefix caching on, vLLM's default, nothing is left on average:** 2% saved 0.05%, the reservation 0.00%, and 5% cost 0.6%. A stopped request then finds most of its prompt in the cache.

**Why 2% is enough here and not elsewhere.** An answer of 64 tokens is 3% of its request, so little has to be kept free. With 400 prompt and 1,000 answer tokens, 5% still left 30% of the work repeated ([README](../../README.md)).

## How close the replay is
| Setting | Steps, theirs and ours | Preemptions | Tokens computed | Steps in which a chunk of prompt falls earlier or later |
|---|---|---|---|---|
| default, 1,716 blocks | 3,224 | 4 | 1,645,136 | 244 |
| default, 1,936 blocks | 3,160 | 44 | 1,726,916 | 236 |
| reservation, 1,936 blocks | 3,160 | 0 | 1,636,752 | 196 |

Four passes and one with a single answer token. The first three columns are equal in every row. Five empty closing steps per run, which their version does not make, are left out.

clock: 33.6 ms per step (with its answer tokens), 0.2603 ms per token computed; check on the third setting: 112.99 s against 113.59 measured (-0.5%)

| Cache, blocks | Setting | Running | Stops | Steps | Tokens computed | Modelled time against the default |
|---|---|---|---|---|---|---|
| 1,716 | default | 13 | 1 | 796 | 331,412 | +0.0% |
| 1,716 | wm0.02 | 13 | 3 | 798 | 335,604 | +1.0% |
| 1,716 | wm0.05 | 12 | 0 | 847 | 329,316 | +1.0% |
| 1,716 | full | 12 | 0 | 847 | 329,316 | +1.0% |
| 1,936 | default | 15 | 11 | 780 | 351,857 | +0.0% |
| 1,936 | wm0.02 | 14 | 0 | 780 | 329,316 | -5.0% |
| 1,936 | wm0.05 | 14 | 0 | 780 | 329,316 | -5.0% |
| 1,936 | full | 14 | 0 | 780 | 329,316 | -5.0% |

| Caching | Setting | Stops per size | Sizes with a stop | Time against the default: mean, best, worst | Slower than the default by over 0.1% |
|---|---|---|---|---|---|
| off | default | 3.8 | 39 of 101 | +0.00%, +0.0%, +0.0% | 0 |
| off | wm0.02 | 0.3 | 9 of 101 | -1.44%, -7.8%, +1.1% | 3 |
| off | wm0.05 | 0.0 | 0 of 101 | -0.90%, -7.8%, +3.8% | 29 |
| off | full | 0.0 | 0 of 101 | -1.53%, -7.8%, +1.4% | 2 |
| on | default | 3.8 | 39 of 101 | +0.00%, +0.0%, +0.0% | 0 |
| on | wm0.02 | 0.3 | 9 of 101 | -0.05%, -1.8%, +1.8% | 11 |
| on | wm0.05 | 0.0 | 0 of 101 | +0.62%, -1.8%, +3.8% | 40 |
| on | full | 0.0 | 0 of 101 | -0.00%, -1.8%, +2.0% | 13 |


- E1 held   [0, 780, 329316]
- E2 FAILED [1, 3]
- E3 held   1.03
- E4 held   93.0
- E5 held   -1.44
- E6 held   -0.09
- E7 FAILED 0.54
- E8 held   [-0.05, -1.44]

## Limits
Time is modelled with two constants from two of their measured settings; it came out 0.5% too low on the third. With caching on, no time was measured for this load. All requests are equal and arrive at once, one shape of load, one GPU's clock. The judge first stopped on an assertion that expected 790 steps per pass; that figure includes a quarter of the extra one-token pass, and the right number is 780. Nothing else in it changed after the runs.

Rebuild: `python gpu/equal-lengths/judge.py gpu/equal-lengths/runs.json`
