# Results: deadline-lognormal

36 runs. Harness errors: 0. Worst load-generator lag: 44.0 ms. Mean measured service time: 10.16 ms (nominal 10).

## brownout

Load stays at 70% of capacity while the service runs 3x slower for 10 s.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 6 | 71.9% ± 0.7 | 87.3% | 0.0% | 28.1% | 99 | 0 (max 0) | 1.00 |
| gcl-aimd | 6 | 78.9% ± 2.8 | 95.9% | 21.0% | 0.1% | 71 | 4 (max 6) | 1.00 |
| gcl-aimd-fastwin | 6 | 81.9% ± 0.5 | 99.5% | 17.8% | 0.3% | 78 | 0 (max 0) | 1.00 |
| gcl-vegas | 6 | 79.9% ± 1.0 | 97.1% | 19.7% | 0.4% | 82 | 9 (max 14) | 1.00 |
| failsafe | 6 | 80.8% ± 0.4 | 98.2% | 16.4% | 2.7% | 96 | 0 (max 0) | 1.00 |
| codel | 6 | 82.0% ± 0.5 | 99.7% | 17.8% | 0.1% | 72 | 0 (max 0) | 1.00 |

![brownout bars](bars_brownout.svg)

![brownout timeline](timeline_brownout.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
