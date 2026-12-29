# The new controller in a real Envoy: results

Predictions were public before the runs ([PREDICTIONS.md](PREDICTIONS.md)). Envoy 1.41.0-dev at 8e992fc377, six commits after the controller was merged, all defaults; GitHub's 4-core machines, x86 and ARM. Load generator at most 37 ms late. Raw output is in `raw/` (unpack the `.gz` files, then `python3 judge.py raw`); the judge's output is in `judged.txt`.

**In short.** Eight of nine predictions held on both machines, one failed on both. The controller refuses nothing under healthy load, but refuses 85 to 88% for five minutes after the server becomes 2.5 times slower, and two hours of overload teach it that slow is normal.

| | Prediction | x86 | ARM | |
|---|---|---|---|---|
| P1 | healthy, 70% load: at most 0.1% refused, eight services | 0.00% | 0.00% | held |
| P2 | 2.5 times slower at 35% load: 80 to 92% refused in the next 300 s | 88.0, 88.2% | 88.0, 88.3% | held |
| P3 | refusals end after 400 to 520 s | 460, 460 s | 460, 460 s | held |
| P4 | the same with recorded times: 80 to 92% | 85.2% | 87.2% | held |
| P5 | the older controller, both limits 51 and 500 samples: at most 5% | 0.7% | 0.6% | held |
| P6 | two hours at twice capacity: limit 1000 at the end | 1000, 1000 | 1000, 1000 | held; reached 69 minutes after the overload began |
| P7 | same: median of admitted requests 1.0 to 1.5 s | 1.26, 1.26 s | 1.26, 1.26 s | held |
| P8 | same, older controller: limit at most 150, median at most 250 ms | 161; 100 ms | 160; 101 ms | **failed**: the limit passed 150 for less than 0.1% of the time; the latency part held |
| P9 | mean of 1 s: at most 1% refused in the last 15 minutes | 0.00% | 0.00% | held; the limit left 3 and passed the 45 places needed after 111 to 120 s |

**Not predicted: the start.** With the default start limit of 3 and 70% load from the first second, 86% was refused in the first 30 s, 51% in the next 30 s, 11% in the next, and nothing after two minutes (mean of 16 runs, 80 ms requests). This was then tested with predictions made first ([S1 to S3](../second-machine/cloud/PREDICTIONS.md), all held on both machines): with the default start 86 to 87% was refused in the first 30 s, with `initial_concurrency: 64` at most 0.11%. The example in Envoy's documentation of this controller uses 200, which avoids the problem.

**The price of each under overload.** Both controllers refused about half of the requests, as they must at twice the capacity. The new one kept 99% of the server busy, the older one 96%, but its admitted requests took 1.26 s instead of 0.10 s (80 ms without load).

**What this does not show.** One synthetic load generator, one backend model with 64 workers, one run per case except where two are given. During overload the documentation already warns that the limit can climb. Whether refusing after a slowdown is wrong depends on the service: the backend here still had room.
