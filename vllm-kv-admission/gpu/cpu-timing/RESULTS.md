# Timed bursts on vLLM's CPU build, prefix caching off and on: results
96 runs on Neoverse-N2, Neoverse-V3, 4 cores, GitHub's shared machines; vLLM 0.36.0, Qwen2.5-0.5B-Instruct. Predictions and rules: [PREDICTIONS.md](PREDICTIONS.md), published before any result. One job is one row; its four runs share a machine. These numbers are for this CPU and this small model. They say nothing about the size of the gain on a GPU.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| K1 | With caching on, stops, steps and scheduled tokens equal the replay in every run | 80% | held |
| K2 | With caching off they equal it too | 90% | held |
| K3 | Caching off: the 5% watermark is faster than the default in every pair, on both workloads | 90% | held |
| K4 | Caching on: its mean gain is smaller than with caching off, on both workloads | 92% | held |
| K5 | Caching on: its mean gain is still above zero on both workloads | 80% | held |
| K6 | A model with three costs (step, one-token parts, other tokens), fitted only on a machine's caching-off runs, gives the caching-on seconds within 5% in at least 9 of 10 runs | 65% | held |
| K7 | That model gives the mean gain with caching on within 2 points of the timed one, on both workloads | 65% | held |

## Every job
| Set, repetition | Seconds: default off / 5% off / default on / 5% on | Gain off | Gain on | Modelled gain on | Model error on (default, 5%) | Error on its own runs | Time in stalled steps, most |
|---|---|---|---|---|---|---|---|
| long-0, 0 | 405 / 348 / 382 / 353 | +16.2% | +8.2% | +7.8% | -0.4, -0.0% | -1.3, +1.5% | 0.0% |
| long-0, 1 | 399 / 343 / 378 / 359 | +16.5% | +5.3% | +8.0% | -0.7, -3.2% | -1.3, +1.5% | 0.0% |
| long-0, 2 | 384 / 337 / 364 / 343 | +13.8% | +5.9% | +8.1% | +0.3, -1.8% | -0.1, +0.1% | 0.0% |
| long-0, 3 | 327 / 277 / 304 / 280 | +18.0% | +8.7% | +10.4% | +0.7, -0.8% | -0.4, +0.5% | 0.1% |
| long-1, 0 | 342 / 297 / 320 / 304 | +15.4% | +5.2% | +8.3% | +0.6, -2.2% | -0.1, +0.1% | 0.0% |
| long-1, 1 | 338 / 298 / 318 / 290 | +13.3% | +9.7% | +8.4% | +0.6, +1.8% | +0.8, -0.9% | 0.0% |
| long-1, 2 | 334 / 295 / 314 / 296 | +13.0% | +5.8% | +8.4% | +0.9, -1.5% | +0.9, -1.1% | 0.0% |
| long-1, 3 | 335 / 290 / 314 / 291 | +15.4% | +7.9% | +8.4% | +0.3, -0.2% | -0.0, +0.0% | 0.0% |
| long-2, 0 | 380 / 339 / 365 / 340 | +12.0% | +7.4% | +7.5% | -0.4, -0.5% | +0.3, -0.3% | 0.0% |
| long-2, 1 | 382 / 343 / 369 / 340 | +11.4% | +8.4% | +7.4% | -0.7, +0.2% | +0.5, -0.5% | 0.0% |
| long-2, 2 | 317 / 274 / 301 / 273 | +15.8% | +10.3% | +10.0% | -0.1, +0.2% | +0.2, -0.3% | 0.0% |
| long-2, 3 | 331 / 286 / 316 / 284 | +15.5% | +11.2% | +9.6% | -1.0, +0.5% | +0.1, -0.1% | 0.0% |
| chat-0, 0 | 248 / 225 / 229 / 225 | +10.3% | +1.6% | +2.7% | +0.4, -0.7% | +0.3, -0.4% | 0.1% |
| chat-0, 1 | 248 / 222 / 230 / 224 | +11.6% | +2.8% | +2.7% | -0.5, -0.4% | -0.2, +0.2% | 0.1% |
| chat-0, 2 | 249 / 225 / 233 / 225 | +10.8% | +3.6% | +2.6% | -1.2, -0.3% | +0.1, -0.1% | 0.1% |
| chat-0, 3 | 251 / 224 / 231 / 225 | +12.3% | +2.4% | +2.6% | +0.2, -0.1% | -0.6, +0.6% | 0.1% |
| chat-1, 0 | 354 / 309 / 322 / 309 | +14.3% | +4.0% | +4.0% | -0.3, -0.3% | +0.3, -0.3% | 0.0% |
| chat-1, 1 | 325 / 274 / 290 / 274 | +18.5% | +5.7% | +5.1% | -0.2, +0.4% | -0.4, +0.5% | 0.0% |
| chat-1, 2 | 310 / 263 / 276 / 262 | +18.1% | +5.3% | +5.5% | +0.2, -0.0% | +0.1, -0.1% | 0.0% |
| chat-1, 3 | 358 / 305 / 321 / 310 | +17.5% | +3.5% | +4.0% | -0.1, -0.6% | -0.9, +1.1% | 0.0% |
| chat-2, 0 | 302 / 275 / 287 / 277 | +10.0% | +3.5% | +4.1% | -1.0, -1.5% | +0.7, -0.8% | 0.0% |
| chat-2, 1 | 309 / 275 / 289 / 279 | +12.2% | +3.4% | +4.1% | -0.5, -1.2% | -0.2, +0.2% | 0.0% |
| chat-2, 2 | 297 / 266 / 278 / 266 | +11.7% | +4.5% | +4.2% | -0.4, -0.1% | +0.1, -0.1% | 0.1% |
| chat-2, 3 | 274 / 241 / 254 / 242 | +13.4% | +5.2% | +4.8% | -0.4, -0.1% | +0.0, -0.0% | 0.0% |

## By processor
PREDICTIONS.md expected one processor type; the jobs landed on more than one. Jobs are compared only within themselves, so the gains stand, but they can be split:

| Processor | Workload | Jobs | Gain, caching off | Gain, caching on |
|---|---|---|---|---|
| Neoverse-N2 | long | 9 | +14.1% | +7.1% |
| Neoverse-N2 | chat | 9 | +12.3% | +3.2% |
| Neoverse-V3 | long | 3 | +16.4% | +10.1% |
| Neoverse-V3 | chat | 3 | +16.7% | +5.4% |

## What the judge printed
```
96 runs planned, 96 there. Missing: none. Wrong lengths or token counts: none
K2 caching off: replay equal in 48 of 48; default runs alone 24 of 24
K1 caching on: replay equal in 48 of 48; default runs alone 24 of 24

long: gain off +14.7% (+11.4 to +18.0); gain on +7.8% (+5.2 to +11.2); modelled +8.5% (+7.4 to +10.4); 12 of 12 jobs complete
   noise: the 5% runs do almost the same work with caching on and off, yet differ by -0.6% (-4.5 to +2.8)
   model error, caching on, default runs +0.0% (-1.0 to +0.9); guess 'as slow as with caching off' would miss by +5.7% (+3.5 to +7.4)
   K7 beside simple guesses: model misses the mean gain by +0.7 points, 'no gain' by -7.8, 'same gain as off' by +6.9
chat: gain off +13.4% (+10.0 to +18.5); gain on +3.8% (+1.6 to +5.7); modelled +3.9% (+2.6 to +5.5); 12 of 12 jobs complete
   noise: the 5% runs do almost the same work with caching on and off, yet differ by -0.5% (-1.7 to +0.1)
   model error, caching on, default runs -0.3% (-1.2 to +0.4); guess 'as slow as with caching off' would miss by +8.7% (+5.5 to +12.3)
   K7 beside simple guesses: model misses the mean gain by +0.1 points, 'no gain' by -3.8, 'same gain as off' by +9.6

K6 counts: all 48 of 48 within 5%; default runs alone 24 of 24
K1 HELD | K2 HELD | K3 HELD | K4 HELD | K5 HELD | K6 HELD | K7 HELD
```
Rows: results/bursts.jsonl (with the start time and size of every step). Check: `python judge.py --reps=0,1,2,3 results/bursts.jsonl`
