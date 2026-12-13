# Results: large-nodeadline

54 runs. Harness errors: 0. Worst load-generator lag: 11.3 ms. Mean measured service time: 80.10 ms (nominal 10).

## brownout-long

Brownout with a 20 s warm-up and a 20 s tail, for the larger service.

| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |
|---|---|---|---|---|---|---|---|---|
| none | 6 | 61.0% ± 0.4 | 68.1% | 0.0% | 39.0% | 729 | 11 (max 11) | 1.00 |
| ratelimit | 6 | 61.0% ± 0.4 | 68.1% | 0.0% | 39.0% | 729 | 11 (max 11) | 1.00 |
| static | 6 | 84.1% ± 0.3 | 93.7% | 9.7% | 6.2% | 766 | 1 (max 1) | 1.00 |
| aimd-ref | 6 | 80.5% ± 0.5 | 90.0% | 19.3% | 0.2% | 467 | 3 (max 4) | 1.00 |
| gcl-aimd | 6 | 58.8% ± 0.4 | 65.6% | 41.0% | 0.2% | 500 | 12 (max 15) | 1.00 |
| gcl-vegas | 6 | 18.2% ± 1.1 | 20.3% | 81.8% | 0.0% | 435 | never | 1.00 |
| gcl-gradient2 | 6 | 39.8% ± 1.3 | 44.3% | 60.1% | 0.1% | 472 | never | 1.00 |
| failsafe | 6 | 47.7% ± 10.2 | 53.3% | 52.1% | 0.1% | 493 | 17 (max 17), never in 5/6 | 1.00 |
| codel | 6 | 89.2% ± 0.2 | 99.5% | 10.4% | 0.4% | 515 | 1 (max 1) | 1.00 |

![brownout-long bars](bars_brownout-long.svg)

![brownout-long timeline](timeline_brownout-long.svg)

Answered in time is the mean over runs with a 95% confidence interval (Student t).
The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.
Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.
