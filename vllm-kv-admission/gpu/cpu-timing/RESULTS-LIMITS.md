# A request limit against the watermark, prefix caching on: results
112 of 112 planned runs. vLLM 0.36.0, CPU build, Qwen2.5-0.5B-Instruct, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [LIMITS-PLAN.md](LIMITS-PLAN.md). The sizes are for this machine, not for a GPU. The limits were tuned on the same requests they are tested on; the watermark was not tuned.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| L1 | Long answers: 5% is ahead of chat's limit (26) by at least 2 points | 80% | held |
| L2 | Chat: 5% is ahead of the long answers' limit (32) by at least 0.5 points | 70% | held |
| L3 | The limit tuned for the workload and 5% are within 2 points of each other, on chat and on long answers | 75% | **failed** |
| L4 | Equal: 5% gains at least 4% over the default | 80% | held |
| L5 | Equal: the best limit (25) is ahead of 5% by at least 1 point | 65% | **failed** |
| L6 | Stops, steps and scheduled tokens equal the replay in all 112 runs | 90% | held |

## What the judge printed
```
jobs per processor: {'Neoverse-N2': 21, 'Neoverse-V3': 7}
112 runs planned, 112 there. Missing: none. Differ from the replay, or wrong lengths: none
chat wm0.05, gain over the default in %: +5.0, sets +3.4, +4.7, +6.9, 95% interval +0.6 to +9.4, jobs +2.5 to +11.3, above zero in 12 of 12
chat seqs26, gain over the default in %: +1.8, sets -0.6, +2.4, +3.6, 95% interval -3.5 to +7.1, jobs -1.0 to +8.3, above zero in 8 of 12
chat seqs32, gain over the default in %: +2.0, sets +2.0, +2.4, +1.4, 95% interval +0.7 to +3.2, jobs -0.6 to +4.1, above zero in 11 of 12
long wm0.05, gain over the default in %: +8.3, sets +7.9, +9.2, +7.8, 95% interval +6.4 to +10.2, jobs +7.0 to +10.3, above zero in 12 of 12
long seqs26, gain over the default in %: +0.6, sets +1.1, +1.1, -0.3, 95% interval -1.4 to +2.6, jobs -1.8 to +3.9, above zero in 6 of 12
long seqs32, gain over the default in %: +7.7, sets +7.7, +8.5, +6.8, 95% interval +5.5 to +9.8, jobs +3.1 to +11.8, above zero in 12 of 12
equal wm0.05, gain over the default in %: +7.6, sets +7.6 (one set: no interval), jobs +5.9 to +10.3, above zero in 4 of 4
equal seqs25, gain over the default in %: +4.6, sets +4.6 (one set: no interval), jobs +3.5 to +5.2, above zero in 4 of 4
equal seqs23, gain over the default in %: +8.6, sets +8.6 (one set: no interval), jobs +7.7 to +9.4, above zero in 4 of 4
chat: 5% ahead of seqs26, points: +3.2, sets +4.0, +2.3, +3.3, 95% interval +1.0 to +5.4, jobs +1.9 to +5.1, above zero in 12 of 12
chat: 5% ahead of seqs32, points: +3.0, sets +1.4, +2.3, +5.5, 95% interval -2.3 to +8.3, jobs +0.6 to +11.9, above zero in 12 of 12
long: 5% ahead of seqs26, points: +7.7, sets +6.8, +8.1, +8.1, 95% interval +5.8 to +9.6, jobs +5.6 to +10.4, above zero in 12 of 12
long: 5% ahead of seqs32, points: +0.7, sets +0.2, +0.7, +1.1, 95% interval -0.4 to +1.7, jobs -2.4 to +4.6, above zero in 8 of 12
equal: 5% ahead of seqs25, points: +3.0, sets +3.0 (one set: no interval), jobs +1.4 to +5.3, above zero in 4 of 4
equal: 5% ahead of seqs23, points: -1.0, sets -1.0 (one set: no interval), jobs -2.2 to +1.4, above zero in 1 of 4
L1 HELD | L2 HELD | L3 FAILED | L4 HELD | L5 FAILED | L6 HELD
```

## Every job
| Set, repetition | Processor | Seconds (stops): default | 5% | Limits |
|---|---|---|---|---|
| chat-0, 0 | Neoverse-N2 | 227 (17) | 219 (0) | 26: 227 (0), 32: 222 (5) |
| chat-0, 1 | Neoverse-V3 | 209 (17) | 204 (0) | 26: 210 (0), 32: 205 (5) |
| chat-0, 2 | Neoverse-V3 | 211 (17) | 204 (0) | 26: 214 (0), 32: 208 (5) |
| chat-0, 3 | Neoverse-N2 | 237 (17) | 228 (0) | 26: 239 (0), 32: 231 (5) |
| chat-1, 0 | Neoverse-V3 | 290 (48) | 273 (1) | 26: 278 (13), 32: 279 (36) |
| chat-1, 1 | Neoverse-V3 | 277 (48) | 263 (1) | 26: 270 (13), 32: 271 (36) |
| chat-1, 2 | Neoverse-N2 | 306 (48) | 293 (1) | 26: 299 (13), 32: 302 (36) |
| chat-1, 3 | Neoverse-N2 | 309 (48) | 300 (1) | 26: 307 (13), 32: 303 (36) |
| chat-2, 0 | Neoverse-N2 | 287 (30) | 271 (0) | 26: 282 (9), 32: 280 (13) |
| chat-2, 1 | Neoverse-N2 | 288 (30) | 274 (0) | 26: 280 (9), 32: 283 (13) |
| chat-2, 2 | Neoverse-N2 | 283 (30) | 268 (0) | 26: 279 (9), 32: 278 (13) |
| chat-2, 3 | Neoverse-N2 | 311 (30) | 279 (0) | 26: 287 (9), 32: 312 (13) |
| equal-0, 0 | Neoverse-N2 | 550 (151) | 514 (71) | 25: 531 (8), 23: 508 (0) |
| equal-0, 1 | Neoverse-N2 | 545 (151) | 515 (71) | 25: 522 (8), 23: 506 (0) |
| equal-0, 2 | Neoverse-N2 | 589 (151) | 534 (71) | 25: 561 (8), 23: 541 (0) |
| equal-0, 3 | Neoverse-N2 | 549 (151) | 512 (71) | 25: 522 (8), 23: 502 (0) |
| long-0, 0 | Neoverse-N2 | 372 (85) | 345 (6) | 26: 369 (0), 32: 361 (0) |
| long-0, 1 | Neoverse-N2 | 371 (85) | 346 (6) | 26: 365 (0), 32: 339 (0) |
| long-0, 2 | Neoverse-V3 | 318 (85) | 293 (6) | 26: 309 (0), 32: 287 (0) |
| long-0, 3 | Neoverse-N2 | 363 (85) | 335 (6) | 26: 366 (0), 32: 337 (0) |
| long-1, 0 | Neoverse-V3 | 277 (82) | 251 (5) | 26: 266 (0), 32: 247 (0) |
| long-1, 1 | Neoverse-V3 | 279 (82) | 254 (5) | 26: 271 (0), 32: 256 (0) |
| long-1, 2 | Neoverse-N2 | 311 (82) | 287 (5) | 26: 317 (0), 32: 292 (0) |
| long-1, 3 | Neoverse-N2 | 306 (82) | 282 (5) | 26: 307 (0), 32: 287 (0) |
| long-2, 0 | Neoverse-N2 | 362 (82) | 332 (6) | 26: 356 (0), 32: 337 (8) |
| long-2, 1 | Neoverse-N2 | 371 (82) | 345 (6) | 26: 376 (0), 32: 352 (8) |
| long-2, 2 | Neoverse-N2 | 357 (82) | 333 (6) | 26: 362 (0), 32: 329 (8) |
| long-2, 3 | Neoverse-N2 | 361 (82) | 334 (6) | 26: 362 (0), 32: 341 (8) |

## Mean first token, no prediction made
Change against the default in the same job; below zero means sooner. Only the mean was recorded; the median can behave differently.

| | Setting | Mean change | Jobs |
|---|---|---|---|
| chat | 5% watermark | -4.5% | -8.8 to -2.2 |
| chat | limit 26 | -0.4% | -6.7 to +4.7 |
| chat | limit 32 | -2.1% | -4.2 to +0.7 |
| long | 5% watermark | -5.8% | -8.7 to -3.5 |
| long | limit 26 | +20.6% | +14.5 to +24.3 |
| long | limit 32 | +4.0% | -0.4 to +8.6 |
| equal | 5% watermark | -0.8% | -4.1 to +1.0 |
| equal | limit 25 | +56.9% | +56.0 to +57.6 |
| equal | limit 23 | +48.0% | +46.0 to +50.2 |

## Why L3 and L5 failed (looked at afterwards)
The limits 25 and 26 were chosen by a time model with one fixed cost per step. On this processor a step takes 7 to 13 ms longer each time the number of running requests passes a multiple of 8: about 86 ms with 24 running, 96 ms with 25, in the equal burst on Neoverse-N2. So 25 and 26 sit just behind a jump, and 23 just before one. That is why 23 beat 25 although it needs 1,000 steps more.

A clock with these jumps, fitted on the recorded steps ([stairs.py](stairs.py)), gives back all nine measured gains within 1.5 points. It names 24 as the best limit for chat and for the equal burst, and 32 for long answers. The number 24 was not timed here. **It was timed right after, and does better than these limits: [RESULTS-LIMITS-2.md](RESULTS-LIMITS-2.md).**

**What stands.** On this machine no limit that was timed was clearly ahead of an untuned 5% watermark; 23 on the equal burst came closest, 1.0 point ahead in one set of requests. A limit can look good or bad by one or two requests, for a reason that has nothing to do with the cache. **What does not:** L1 and L2 held, but chat's limit was handicapped by the jump, so the size of L1 is too large.
