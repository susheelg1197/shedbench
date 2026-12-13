# Results: large-deadline

60 runs. Harness errors: 0. Worst load-generator lag: 22.9 ms. Mean measured service time: 80.15 ms (nominal 10).

## brownout-long

Brownout with a 20 s warm-up and a 20 s tail, for the larger service.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 6 | 90.7% ± 0.2 | 101.3% | 0.0% | 9.3% | 779 | 0 (max 0) | 1.00 |
| ratelimit | 6 | 90.7% ± 0.2 | 101.3% | 0.0% | 9.3% | 779 | 0 (max 0) | 1.00 |
| static | 6 | 90.2% ± 0.1 | 100.7% | 6.1% | 3.7% | 748 | 0 (max 1) | 1.00 |
| aimd-ref | 6 | 80.7% ± 0.6 | 90.3% | 19.1% | 0.2% | 463 | 4 (max 4) | 1.00 |
| gcl-aimd | 6 | 35.1% ± 1.2 | 39.3% | 64.8% | 0.1% | 495 | never | 1.00 |
| gcl-aimd-fastwin | 6 | 77.0% ± 1.1 | 86.1% | 22.8% | 0.1% | 440 | 4 (max 6) | 1.00 |
| gcl-vegas | 6 | 17.4% ± 2.9 | 19.5% | 82.5% | 0.0% | 446 | never | 1.00 |
| gcl-gradient2 | 6 | 40.2% ± 1.5 | 44.9% | 59.6% | 0.1% | 477 | never | 1.00 |
| failsafe | 6 | 48.0% ± 10.6 | 53.6% | 51.9% | 0.1% | 487 | 17 (max 17), never in 5/6 | 1.00 |
| codel | 6 | 89.6% ± 0.2 | 99.9% | 10.1% | 0.4% | 522 | 1 (max 1) | 1.00 |

![brownout-long bars](bars_brownout-long.svg)

![brownout-long timeline](timeline_brownout-long.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
