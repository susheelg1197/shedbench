# Results: nodeadline

360 runs. Harness errors: 0. Worst load-generator lag: 15.0 ms. Mean measured service time: 10.12 ms (nominal 10).

## spike

Load doubles past capacity for 10 s, then returns to half.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 9.9% ± 0.2 | 15.6% | 0.0% | 90.1% | 84 | never | 1.00 |
| ratelimit | 10 | 43.8% ± 7.4 | 69.2% | 36.2% | 20.0% | 96 | 1 (max 1) | 1.00 |
| static | 10 | 63.3% ± 0.3 | 100.0% | 36.7% | 0.0% | 72 | 0 (max 0) | 1.00 |
| aimd-ref | 10 | 63.1% ± 0.3 | 99.7% | 36.6% | 0.2% | 87 | 0 (max 0) | 1.00 |
| gcl-aimd | 10 | 63.2% ± 0.3 | 99.9% | 36.8% | 0.0% | 56 | 0 (max 0) | 1.00 |
| gcl-vegas | 10 | 63.2% ± 0.3 | 99.8% | 36.8% | 0.0% | 54 | 0 (max 0) | 1.00 |
| gcl-gradient2 | 10 | 63.3% ± 0.3 | 99.9% | 36.7% | 0.0% | 58 | 0 (max 0) | 1.00 |
| failsafe | 10 | 63.3% ± 0.3 | 99.9% | 36.7% | 0.0% | 64 | 0 (max 0) | 1.00 |
| codel | 10 | 63.2% ± 0.2 | 99.8% | 36.8% | 0.0% | 60 | 0 (max 0) | 1.00 |

![spike bars](bars_spike.svg)

![spike timeline](timeline_spike.svg)

## brownout

Load stays at 70% of capacity while the service runs 3x slower for 10 s.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 25.3% ± 0.9 | 30.7% | 0.0% | 74.7% | 79 | 13 (max 13) | 1.00 |
| ratelimit | 10 | 25.3% ± 0.8 | 30.8% | 0.0% | 74.7% | 80 | 13 (max 13) | 1.00 |
| static | 10 | 72.1% ± 0.5 | 87.5% | 17.6% | 10.3% | 97 | 0 (max 0) | 1.00 |
| aimd-ref | 10 | 80.7% ± 0.3 | 98.0% | 18.0% | 1.3% | 83 | 0 (max 0) | 1.00 |
| gcl-aimd | 10 | 79.3% ± 0.4 | 96.3% | 17.9% | 2.8% | 92 | 0 (max 0) | 1.00 |
| gcl-vegas | 10 | 79.9% ± 0.3 | 97.0% | 18.3% | 1.8% | 88 | 0 (max 6) | 1.00 |
| gcl-gradient2 | 10 | 79.5% ± 0.4 | 96.5% | 17.7% | 2.8% | 93 | 0 (max 0) | 1.00 |
| failsafe | 10 | 77.8% ± 0.7 | 94.5% | 17.7% | 4.5% | 95 | 0 (max 0) | 1.00 |
| codel | 10 | 81.0% ± 0.3 | 98.3% | 18.2% | 0.9% | 80 | 0 (max 0) | 1.00 |

![brownout bars](bars_brownout.svg)

![brownout timeline](timeline_brownout.svg)

## ramp

Load climbs in steps from 60% to 200% of capacity, then drops back.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 22.8% ± 1.5 | 30.0% | 0.0% | 77.2% | 95 | never | 1.00 |
| ratelimit | 10 | 50.1% ± 10.2 | 65.7% | 23.5% | 26.5% | 95 | 1 (max 1) | 1.00 |
| static | 10 | 75.8% ± 0.3 | 99.7% | 24.1% | 0.0% | 70 | 0 (max 0) | 1.00 |
| aimd-ref | 10 | 75.7% ± 0.3 | 99.5% | 24.0% | 0.3% | 87 | 0 (max 0) | 1.00 |
| gcl-aimd | 10 | 75.2% ± 0.3 | 98.9% | 24.8% | 0.0% | 60 | 0 (max 0) | 1.00 |
| gcl-vegas | 10 | 75.4% ± 0.4 | 99.1% | 24.6% | 0.0% | 55 | 0 (max 0) | 1.00 |
| gcl-gradient2 | 10 | 75.6% ± 0.3 | 99.4% | 24.4% | 0.0% | 58 | 0 (max 0) | 1.00 |
| failsafe | 10 | 75.7% ± 0.3 | 99.5% | 24.3% | 0.0% | 64 | 0 (max 0) | 1.00 |
| codel | 10 | 75.1% ± 0.3 | 98.8% | 24.9% | 0.0% | 54 | 0 (max 0) | 1.00 |

![ramp bars](bars_ramp.svg)

![ramp timeline](timeline_ramp.svg)

## retrystorm

A 3 s spike to 200% while every caller retries a failed request up to twice.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 17.7% ± 0.2 | 20.3% | 0.0% | 82.3% | 79 | never | 2.65 |
| ratelimit | 10 | 67.8% ± 21.2 | 77.7% | 24.1% | 8.1% | 148 | 0 (max 0), never in 3/10 | 1.73 |
| static | 10 | 87.3% ± 0.2 | 100.2% | 12.7% | 0.0% | 109 | 0 (max 0) | 1.36 |
| aimd-ref | 10 | 87.0% ± 0.2 | 99.8% | 13.0% | 0.0% | 118 | 0 (max 0) | 1.36 |
| gcl-aimd | 10 | 87.2% ± 0.2 | 100.1% | 12.8% | 0.0% | 89 | 0 (max 0) | 1.38 |
| gcl-vegas | 10 | 87.2% ± 0.2 | 100.1% | 12.8% | 0.0% | 93 | 0 (max 0) | 1.38 |
| gcl-gradient2 | 10 | 87.3% ± 0.2 | 100.2% | 12.7% | 0.0% | 96 | 0 (max 0) | 1.37 |
| failsafe | 10 | 87.3% ± 0.2 | 100.2% | 12.7% | 0.0% | 100 | 0 (max 0) | 1.36 |
| codel | 10 | 84.4% ± 0.3 | 96.8% | 14.4% | 1.2% | 131 | 0 (max 0) | 1.41 |

![retrystorm bars](bars_retrystorm.svg)

![retrystorm timeline](timeline_retrystorm.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
