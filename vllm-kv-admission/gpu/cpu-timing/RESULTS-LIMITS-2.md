# Request limits 24 and 32 against the watermark, prefix caching on: results
112 of 112 planned runs. vLLM 0.36.0, CPU build, Qwen2.5-0.5B-Instruct, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [LIMITS-PLAN-2.md](LIMITS-PLAN-2.md). The sizes are for this machine, not for a GPU. The limits were tuned on the same requests they are tested on; the watermark was not tuned.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| N1 | Chat: 24 and 5% are within 2 points of each other | 75% | held |
| N2 | Long answers: 5% is ahead of chat's limit (24) by at least 4 points | 90% | **failed** |
| N3 | Long answers: 32 and 5% are within 2 points of each other | 80% | held |
| N4 | Equal: 24 is ahead of 5% by at least 0.5 points | 60% | held |
| N5 | Stops, steps and scheduled tokens equal the replay in all 112 runs | 95% | held |

## What the judge printed
```
jobs per processor: {'Neoverse-N2': 24, 'Neoverse-V3': 4}
112 runs planned, 112 there. Missing: none. Differ from the replay, or wrong lengths: none
chat wm0.05, gain over the default in %: +4.4, sets +2.9, +5.1, +5.1, 95% interval +1.2 to +7.5, jobs +1.8 to +5.9, above zero in 12 of 12
chat seqs24, gain over the default in %: +5.0, sets +1.9, +7.9, +5.1, 95% interval -2.4 to +12.4, jobs +1.2 to +10.1, above zero in 12 of 12
chat seqs32, gain over the default in %: +2.3, sets +2.1, +2.5, +2.2, 95% interval +1.8 to +2.7, jobs +1.2 to +4.0, above zero in 12 of 12
long wm0.05, gain over the default in %: +8.1, sets +7.9, +7.7, +8.8, 95% interval +6.8 to +9.5, jobs +2.7 to +10.4, above zero in 12 of 12
long seqs24, gain over the default in %: +4.4, sets +3.8, +3.4, +6.1, 95% interval +0.7 to +8.1, jobs +0.3 to +10.2, above zero in 12 of 12
long seqs32, gain over the default in %: +7.7, sets +8.6, +7.2, +7.1, 95% interval +5.6 to +9.7, jobs +5.7 to +11.3, above zero in 12 of 12
equal wm0.05, gain over the default in %: +7.7, sets +7.7 (one set: no interval), jobs +6.4 to +8.6, above zero in 4 of 4
equal seqs24, gain over the default in %: +13.4, sets +13.4 (one set: no interval), jobs +12.3 to +15.7, above zero in 4 of 4
equal seqs32, gain over the default in %: +9.2, sets +9.2 (one set: no interval), jobs +8.7 to +10.5, above zero in 4 of 4
chat: 5% ahead of seqs24, points: -0.6, sets +1.0, -2.7, -0.1, 95% interval -5.4 to +4.2, jobs -4.3 to +1.5, above zero in 6 of 12
chat: 5% ahead of seqs32, points: +2.1, sets +0.8, +2.6, +2.9, 95% interval -0.7 to +4.9, jobs -0.6 to +4.4, above zero in 10 of 12
long: 5% ahead of seqs24, points: +3.7, sets +4.1, +4.4, +2.7, 95% interval +1.4 to +6.0, jobs -0.1 to +5.3, above zero in 11 of 12
long: 5% ahead of seqs32, points: +0.5, sets -0.7, +0.5, +1.7, 95% interval -2.4 to +3.4, jobs -3.8 to +2.8, above zero in 8 of 12
equal: 5% ahead of seqs24, points: -5.6, sets -5.6 (one set: no interval), jobs -7.2 to -4.3, above zero in 0 of 4
equal: 5% ahead of seqs32, points: -1.5, sets -1.5 (one set: no interval), jobs -2.6 to -0.3, above zero in 0 of 4
N1 HELD | N2 FAILED | N3 HELD | N4 HELD | N5 HELD
```

## Every job
| Set, repetition | Processor | Seconds (stops): default | 5% | Limits |
|---|---|---|---|---|
| chat-0, 0 | Neoverse-N2 | 232 (17) | 225 (0) | 24: 226 (0), 32: 225 (5) |
| chat-0, 1 | Neoverse-N2 | 226 (17) | 222 (0) | 24: 223 (0), 32: 221 (5) |
| chat-0, 2 | Neoverse-V3 | 213 (17) | 207 (0) | 24: 209 (0), 32: 211 (5) |
| chat-0, 3 | Neoverse-N2 | 243 (17) | 234 (0) | 24: 238 (0), 32: 239 (5) |
| chat-1, 0 | Neoverse-V3 | 288 (48) | 272 (1) | 24: 261 (0), 32: 279 (36) |
| chat-1, 1 | Neoverse-N2 | 318 (48) | 303 (1) | 24: 296 (0), 32: 311 (36) |
| chat-1, 2 | Neoverse-N2 | 328 (48) | 311 (1) | 24: 306 (0), 32: 319 (36) |
| chat-1, 3 | Neoverse-N2 | 310 (48) | 297 (1) | 24: 290 (0), 32: 304 (36) |
| chat-2, 0 | Neoverse-N2 | 293 (30) | 277 (0) | 24: 275 (0), 32: 282 (13) |
| chat-2, 1 | Neoverse-N2 | 284 (30) | 274 (0) | 24: 272 (0), 32: 278 (13) |
| chat-2, 2 | Neoverse-V3 | 257 (30) | 243 (0) | 24: 244 (0), 32: 254 (13) |
| chat-2, 3 | Neoverse-N2 | 277 (30) | 264 (0) | 24: 265 (0), 32: 273 (13) |
| equal-0, 0 | Neoverse-N2 | 545 (151) | 512 (71) | 24: 484 (5), 32: 500 (33) |
| equal-0, 1 | Neoverse-N2 | 589 (151) | 548 (71) | 24: 525 (5), 32: 542 (33) |
| equal-0, 2 | Neoverse-N2 | 572 (151) | 527 (71) | 24: 507 (5), 32: 517 (33) |
| equal-0, 3 | Neoverse-N2 | 568 (151) | 524 (71) | 24: 491 (5), 32: 522 (33) |
| long-0, 0 | Neoverse-N2 | 377 (85) | 342 (6) | 24: 359 (0), 32: 339 (0) |
| long-0, 1 | Neoverse-N2 | 369 (85) | 359 (6) | 24: 368 (0), 32: 347 (0) |
| long-0, 2 | Neoverse-N2 | 370 (85) | 336 (6) | 24: 349 (0), 32: 340 (0) |
| long-0, 3 | Neoverse-N2 | 362 (85) | 334 (6) | 24: 348 (0), 32: 335 (0) |
| long-1, 0 | Neoverse-N2 | 317 (82) | 295 (5) | 24: 307 (0), 32: 298 (0) |
| long-1, 1 | Neoverse-N2 | 321 (82) | 295 (5) | 24: 305 (0), 32: 294 (0) |
| long-1, 2 | Neoverse-N2 | 326 (82) | 303 (5) | 24: 315 (0), 32: 306 (0) |
| long-1, 3 | Neoverse-N2 | 310 (82) | 291 (5) | 24: 305 (0), 32: 290 (0) |
| long-2, 0 | Neoverse-N2 | 376 (82) | 345 (6) | 24: 359 (0), 32: 351 (8) |
| long-2, 1 | Neoverse-N2 | 367 (82) | 342 (6) | 24: 353 (0), 32: 347 (8) |
| long-2, 2 | Neoverse-V3 | 300 (82) | 273 (6) | 24: 273 (0), 32: 274 (8) |
| long-2, 3 | Neoverse-N2 | 363 (82) | 335 (6) | 24: 344 (0), 32: 344 (8) |

## Mean first token, no prediction made
Change against the default in the same job; below zero means sooner. Only the mean was recorded; the median can behave differently.

| | Setting | Mean change | Jobs |
|---|---|---|---|
| chat | 5% watermark | -3.9% | -5.6 to -1.5 |
| chat | limit 24 | -2.3% | -7.7 to +3.2 |
| chat | limit 32 | -2.4% | -4.9 to +0.2 |
| long | 5% watermark | -5.9% | -7.5 to -3.9 |
| long | limit 24 | +18.2% | +9.5 to +22.4 |
| long | limit 32 | +4.4% | -0.1 to +7.5 |
| equal | 5% watermark | -0.7% | -1.8 to +0.4 |
| equal | limit 24 | +44.7% | +43.5 to +45.8 |
| equal | limit 32 | +37.8% | +36.3 to +39.4 |

## Reading
- **A request limit tuned to the traffic does about as well as an untuned 5% watermark:** 24 on chat (+5.0% against +4.4%) and 32 on long answers (+7.7% against +8.1%).
- **It is fragile:** in the first test, an hour earlier, 26 gained 1.8% on chat (24 here: 5.0%). On equal long answers 23, 24 and 25 gained 8.6, 13.4 and 4.6%; 23 is the number that really fits in full.
- **On other traffic it cost about half of the gain, less than we predicted (N2).** Chat's limit gained 4.4% on long answers, where 5% gained 8.1%, and there it delayed the mean first token by 18%, while 5% brought it 6% sooner. The other way, 32 on chat gained 2.3% against 4.4%.
- **When all answers have the same length, the limit won clearly:** 24, one more than fit in full, gained 13.4% against 7.7%. It then runs requests in groups, and the mean first token came 45% later. One set of requests only.
- **Our clock with jumps underrates 24.** It said +2.9, +0.7 and +8.7% for the three workloads; timed were +5.0, +4.4 and +13.4%. For 5% and 32 it was within 1.1 points. The replay in [LIMITS-TRANSFER.md](LIMITS-TRANSFER.md) uses that clock, so its "ahead in 18 of 264 cases" is too hard on limits near 24.
- The limits were tuned on the requests they were tested on; the watermark was not tuned. The first test ([RESULTS-LIMITS.md](RESULTS-LIMITS.md)) used 25 and 26, which sit just behind a jump in this processor's step time, and made limits look worse than they are.
