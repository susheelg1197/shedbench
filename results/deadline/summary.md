# Results: deadline

400 runs. Harness errors: 0. Worst load-generator lag: 111.9 ms. Mean measured service time: 10.13 ms (nominal 10).

## spike

Load doubles past capacity for 10 s, then returns to half.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 62.8% ± 0.2 | 99.0% | 0.0% | 37.2% | 100 | 0 (max 0) | 1.00 |
| ratelimit | 10 | 63.2% ± 0.2 | 99.8% | 36.2% | 0.6% | 92 | 0 (max 0) | 1.00 |
| static | 10 | 63.3% ± 0.3 | 100.0% | 36.6% | 0.0% | 72 | 0 (max 0) | 1.00 |
| aimd-ref | 10 | 63.3% ± 0.3 | 100.0% | 36.5% | 0.3% | 86 | 0 (max 0) | 1.00 |
| gcl-aimd | 10 | 63.2% ± 0.3 | 99.8% | 36.8% | 0.0% | 54 | 0 (max 0) | 1.00 |
| gcl-aimd-fastwin | 10 | 63.3% ± 0.3 | 100.0% | 36.6% | 0.1% | 78 | 0 (max 0) | 1.00 |
| gcl-vegas | 10 | 63.1% ± 0.3 | 99.8% | 36.9% | 0.0% | 54 | 0 (max 0) | 1.00 |
| gcl-gradient2 | 10 | 63.2% ± 0.3 | 99.9% | 36.7% | 0.0% | 58 | 0 (max 0) | 1.00 |
| failsafe | 10 | 63.3% ± 0.3 | 99.9% | 36.7% | 0.0% | 64 | 0 (max 0), never in 1/10 | 1.00 |
| codel | 10 | 63.2% ± 0.3 | 99.8% | 36.8% | 0.0% | 60 | 0 (max 0) | 1.00 |

![spike bars](bars_spike.svg)

![spike timeline](timeline_spike.svg)

## brownout

Load stays at 70% of capacity while the service runs 3x slower for 10 s.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 82.4% ± 0.3 | 100.1% | 0.0% | 17.6% | 99 | 0 (max 0) | 1.00 |
| ratelimit | 10 | 82.3% ± 0.3 | 100.0% | 0.0% | 17.6% | 99 | 0 (max 4) | 1.00 |
| static | 10 | 82.3% ± 0.3 | 99.9% | 11.4% | 6.3% | 96 | 0 (max 0) | 1.00 |
| aimd-ref | 10 | 82.1% ± 0.3 | 99.7% | 16.7% | 1.2% | 84 | 0 (max 0) | 1.00 |
| gcl-aimd | 10 | 64.6% ± 3.2 | 78.5% | 34.9% | 0.5% | 75 | 10 (max 13) | 1.00 |
| gcl-aimd-fastwin | 10 | 76.4% ± 1.2 | 92.8% | 23.1% | 0.5% | 72 | 1 (max 1) | 1.00 |
| gcl-vegas | 10 | 81.1% ± 0.5 | 98.5% | 17.4% | 1.4% | 87 | 3 (max 9) | 1.00 |
| gcl-gradient2 | 10 | 82.3% ± 0.4 | 99.9% | 15.2% | 2.5% | 92 | 0 (max 0) | 1.00 |
| failsafe | 10 | 82.3% ± 0.3 | 99.9% | 14.3% | 3.4% | 94 | 0 (max 0) | 1.00 |
| codel | 10 | 81.9% ± 0.3 | 99.4% | 17.2% | 0.9% | 81 | 0 (max 2) | 1.00 |

![brownout bars](bars_brownout.svg)

![brownout timeline](timeline_brownout.svg)

## ramp

Load climbs in steps from 60% to 200% of capacity, then drops back.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 75.8% ± 0.2 | 99.5% | 0.0% | 24.2% | 100 | 0 (max 0) | 1.00 |
| ratelimit | 10 | 75.8% ± 0.2 | 99.7% | 23.5% | 0.7% | 92 | 0 (max 0) | 1.00 |
| static | 10 | 75.8% ± 0.2 | 99.7% | 24.1% | 0.0% | 70 | 0 (max 0) | 1.00 |
| aimd-ref | 10 | 76.0% ± 0.3 | 99.9% | 23.7% | 0.3% | 87 | 0 (max 0) | 1.00 |
| gcl-aimd | 10 | 75.0% ± 0.4 | 98.7% | 25.0% | 0.0% | 56 | 0 (max 0) | 1.00 |
| gcl-aimd-fastwin | 10 | 75.7% ± 0.3 | 99.5% | 24.2% | 0.1% | 78 | 0 (max 0) | 1.00 |
| gcl-vegas | 10 | 75.2% ± 0.3 | 98.8% | 24.8% | 0.0% | 53 | 0 (max 0) | 1.00 |
| gcl-gradient2 | 10 | 75.6% ± 0.3 | 99.4% | 24.4% | 0.0% | 58 | 0 (max 0) | 1.00 |
| failsafe | 10 | 75.7% ± 0.3 | 99.6% | 24.3% | 0.0% | 63 | 0 (max 0) | 1.00 |
| codel | 10 | 75.1% ± 0.3 | 98.8% | 24.9% | 0.0% | 54 | 0 (max 0) | 1.00 |

![ramp bars](bars_ramp.svg)

![ramp timeline](timeline_ramp.svg)

## retrystorm

A 3 s spike to 200% while every caller retries a failed request up to twice.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 87.3% ± 0.3 | 100.2% | 0.0% | 12.7% | 364 | 0 (max 1) | 1.37 |
| ratelimit | 10 | 87.3% ± 0.2 | 100.2% | 12.6% | 0.0% | 124 | 0 (max 0) | 1.36 |
| static | 10 | 87.3% ± 0.2 | 100.2% | 12.7% | 0.0% | 109 | 0 (max 0) | 1.36 |
| aimd-ref | 10 | 87.4% ± 0.3 | 100.3% | 12.6% | 0.0% | 119 | 0 (max 0) | 1.36 |
| gcl-aimd | 10 | 87.2% ± 0.2 | 100.1% | 12.8% | 0.0% | 89 | 0 (max 0) | 1.38 |
| gcl-aimd-fastwin | 10 | 87.4% ± 0.2 | 100.3% | 12.6% | 0.0% | 110 | 0 (max 0) | 1.37 |
| gcl-vegas | 10 | 87.2% ± 0.2 | 100.1% | 12.8% | 0.0% | 92 | 0 (max 0) | 1.38 |
| gcl-gradient2 | 10 | 87.3% ± 0.2 | 100.2% | 12.7% | 0.0% | 96 | 0 (max 0) | 1.37 |
| failsafe | 10 | 87.3% ± 0.2 | 100.2% | 12.7% | 0.0% | 100 | 0 (max 0) | 1.37 |
| codel | 10 | 87.3% ± 0.3 | 100.2% | 12.5% | 0.3% | 140 | 0 (max 0) | 1.38 |

![retrystorm bars](bars_retrystorm.svg)

![retrystorm timeline](timeline_retrystorm.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
