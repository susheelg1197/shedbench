# Results: steady-lognormal

24 runs. Harness errors: 0. Worst load-generator lag: 38.4 ms. Mean measured service time: 80.03 ms (nominal 10).

## steady

Healthy service at a constant 70% of capacity for 60 s. Nothing goes wrong; any rejection is the strategy's own doing.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| aimd-ref | 4 | 100.0% ± 0.0 | 100.0% | 0.0% | 0.0% | 225 | 0 (max 0) | 1.00 |
| gcl-aimd | 4 | 73.6% ± 0.3 | 73.6% | 26.4% | 0.0% | 224 | 42 (max 43) | 1.00 |
| gcl-vegas | 4 | 26.9% ± 6.1 | 26.9% | 73.1% | 0.0% | 224 | never | 1.00 |
| gcl-gradient2 | 4 | 71.1% ± 18.2 | 71.1% | 28.9% | 0.0% | 225 | 53 (max 55), never in 1/4 | 1.00 |
| failsafe | 4 | 74.3% ± 22.0 | 74.3% | 25.7% | 0.0% | 224 | 31 (max 52), never in 1/4 | 1.00 |
| codel | 4 | 100.0% ± 0.0 | 100.0% | 0.0% | 0.0% | 224 | 0 (max 0) | 1.00 |

![steady bars](bars_steady.svg)

![steady timeline](timeline_steady.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
