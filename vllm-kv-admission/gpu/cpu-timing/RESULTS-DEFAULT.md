# A 2% watermark with prefix caching on: results
96 of 96 planned runs. vLLM 0.36.0, CPU build, Qwen2.5-0.5B-Instruct, bursts of 128 requests, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [DEFAULT-PLAN.md](DEFAULT-PLAN.md). The sizes are for this machine, not for a GPU, and this test cannot show harm to traffic that is rarely stopped.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| M1 | 2% is faster than the default in at least 10 of 12 jobs on both workloads | 80% | held |
| M2 | Its mean gain is at least 2% on chat and 4% on long answers | 80% | held |
| M3 | 2% and 5% are within 2 points of each other on both workloads | 80% | held |
| M4 | Stops, steps and scheduled tokens equal the replay in all 96 runs | 90% | held |

## What the judge printed
```
jobs per processor and set: {('Neoverse-N2', 'chat-0'): 3, ('Neoverse-N2', 'chat-1'): 4, ('Neoverse-N2', 'chat-2'): 4, ('Neoverse-N2', 'long-0'): 2, ('Neoverse-N2', 'long-1'): 4, ('Neoverse-N2', 'long-2'): 4, ('Neoverse-V3', 'chat-0'): 1, ('Neoverse-V3', 'long-0'): 2}
96 runs planned, 96 there. Missing: none. Differ from the replay, or wrong lengths: none
chat: the default against itself -0.2% (-4.3 to +2.6)
chat wm0.02: mean gain +3.2%, sets +3.0, +3.8, +2.9, 95% interval +2.0 to +4.4, above zero in 12 of 12
chat wm0.05: mean gain +3.7%, sets +3.1, +4.1, +3.8, 95% interval +2.4 to +5.0, above zero in 12 of 12
long: the default against itself +0.3% (-0.9 to +1.2)
long wm0.02: mean gain +6.7%, sets +7.1, +6.7, +6.3, 95% interval +5.7 to +7.7, above zero in 12 of 12
long wm0.05: mean gain +8.6%, sets +9.2, +8.3, +8.3, 95% interval +7.2 to +10.0, above zero in 12 of 12
M1 HELD | M2 HELD | M3 HELD | M4 HELD
```

## Every job
| Set, repetition | Processor | Seconds: default / default again | 2% | 5% | Stops: default, 2%, 5% |
|---|---|---|---|---|---|
| chat-0, 0 | Neoverse-N2 | 237 / 227 | 223 | 225 | 17, 1, 0 |
| chat-0, 1 | Neoverse-V3 | 207 / 212 | 209 | 204 | 17, 1, 0 |
| chat-0, 2 | Neoverse-N2 | 236 / 241 | 230 | 229 | 17, 1, 0 |
| chat-0, 3 | Neoverse-N2 | 231 / 233 | 222 | 226 | 17, 1, 0 |
| chat-1, 0 | Neoverse-N2 | 324 / 312 | 308 | 303 | 48, 9, 1 |
| chat-1, 1 | Neoverse-N2 | 313 / 315 | 304 | 302 | 48, 9, 1 |
| chat-1, 2 | Neoverse-N2 | 306 / 306 | 292 | 293 | 48, 9, 1 |
| chat-1, 3 | Neoverse-N2 | 309 / 316 | 302 | 303 | 48, 9, 1 |
| chat-2, 0 | Neoverse-N2 | 291 / 287 | 276 | 275 | 30, 5, 0 |
| chat-2, 1 | Neoverse-N2 | 300 / 301 | 296 | 285 | 30, 5, 0 |
| chat-2, 2 | Neoverse-N2 | 287 / 280 | 280 | 280 | 30, 5, 0 |
| chat-2, 3 | Neoverse-N2 | 281 / 283 | 271 | 274 | 30, 5, 0 |
| long-0, 0 | Neoverse-V3 | 322 / 321 | 299 | 292 | 85, 19, 6 |
| long-0, 1 | Neoverse-N2 | 362 / 365 | 341 | 336 | 85, 19, 6 |
| long-0, 2 | Neoverse-N2 | 378 / 378 | 358 | 343 | 85, 19, 6 |
| long-0, 3 | Neoverse-V3 | 325 / 328 | 301 | 302 | 85, 19, 6 |
| long-1, 0 | Neoverse-N2 | 329 / 332 | 312 | 305 | 82, 20, 5 |
| long-1, 1 | Neoverse-N2 | 315 / 319 | 299 | 292 | 82, 20, 5 |
| long-1, 2 | Neoverse-N2 | 312 / 313 | 290 | 290 | 82, 20, 5 |
| long-1, 3 | Neoverse-N2 | 315 / 312 | 293 | 288 | 82, 20, 5 |
| long-2, 0 | Neoverse-N2 | 354 / 353 | 330 | 329 | 82, 25, 6 |
| long-2, 1 | Neoverse-N2 | 363 / 367 | 344 | 333 | 82, 25, 6 |
| long-2, 2 | Neoverse-N2 | 351 / 352 | 335 | 326 | 82, 25, 6 |
| long-2, 3 | Neoverse-N2 | 372 / 370 | 346 | 342 | 82, 25, 6 |

## Looked at afterwards: the mean first token
No prediction was made for this. Only the mean was recorded in the bursts; the median can behave differently.

| | Default again | 2% | 5% |
|---|---|---|---|
| chat | -0.5% (-4.1 to +2.4) | -3.6% (-6.4 to +0.3) | -3.8% (-7.0 to -1.8) |
| long | +0.4% (-1.0 to +1.5) | -5.5% (-7.3 to -3.6) | -6.1% (-8.0 to -4.7) |

Below zero means sooner. Change of the mean first token against the default in the same job, 12 jobs each.
