# The cloud provider's settings and a cold start, on two other machines: predictions
Written December 28, 2026, 18:02 (US Eastern), before any of these runs.

**Correction.** [PREDICTIONS-single-runs.md](../PREDICTIONS-single-runs.md) said that these machines are too small for the 500-slot server. That was a guess. In the order test their load generators were at most 7 ms late, against 149 ms on the Mac, so the runs are tried here, unchanged: groups ali0 to ali4 (services A, B, C, D, H; 500 workers; 4,375 requests a second for each service; the guide's example, and the same with `min_concurrency` 400 and 2,000 samples). Counted, as before, after the first 5.5 minutes. Envoy 1.40.2, x86 and ARM, one run each. A group whose generator was ever more than 300 ms late is void and is not judged.

| | Prediction, on each machine | On the Mac | Confidence |
|---|---|---|---|
| C1 | the guide's example refuses at least 40% on H | 84%, 64% | 80% |
| C2 | the example refuses 7.5 to 10.5% on C | 8.9% (9.1% in a void run) | 82% |
| C3 | the example refuses 5 to 8% on B | 6.7% | 82% |
| C4 | the example refuses at most 1.5% on A and on D | 0.7%, 0.8%; 0.5% | 85% |
| C5 | with the two changes, H, C and B refuse at most 0.1% | under 0.01% | 85% |
| C6 | with the two changes, B at 150% load does at least 90% useful work, no timeouts | 98.1%, none | 82% |
| C7 | no group is void | one of seven | 60% |

**Cold start of the new controller** (group start, in `../../ewma-real`, image as there). With the defaults it refused 86% in the first 30 s at 70% load (seen on December 28, 2026, in 16 runs, not predicted). Here two arms with the defaults and two with `initial_concurrency: 64` start under 70% load, one of each on recorded times (A).

| | Prediction, on each machine | Confidence |
|---|---|---|
| S1 | defaults: 75 to 95% refused in the first 30 s, both arms | 90% |
| S2 | start at 64: at most 5% refused in the first two minutes, both arms | 78% |
| S3 | all four refuse at most 0.1% from minute 3 to minute 8 | 88% |
