# Results: steady-exp

24 runs. Harness errors: 0. Worst load-generator lag: 11.5 ms. Mean measured service time: 80.23 ms (nominal 10).

## steady

Healthy service at a constant 70% of capacity for 60 s. Nothing goes wrong; any rejection is the strategy's own doing.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| aimd-ref | 4 | 100.0% ± 0.0 | 100.0% | 0.0% | 0.0% | 370 | 0 (max 0) | 1.00 |
| gcl-aimd | 4 | 73.5% ± 0.5 | 73.5% | 26.4% | 0.0% | 372 | 42 (max 44) | 1.00 |
| gcl-vegas | 4 | 20.0% ± 0.9 | 20.0% | 80.0% | 0.0% | 370 | never | 1.00 |
| gcl-gradient2 | 4 | 47.8% ± 4.6 | 47.8% | 52.2% | 0.0% | 371 | never | 1.00 |
| failsafe | 4 | 69.8% ± 23.1 | 69.8% | 30.2% | 0.0% | 370 | 49 (max 52), never in 1/4 | 1.00 |
| codel | 4 | 100.0% ± 0.0 | 100.0% | 0.0% | 0.0% | 370 | 0 (max 0) | 1.00 |

![steady bars](bars_steady.svg)

![steady timeline](timeline_steady.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
