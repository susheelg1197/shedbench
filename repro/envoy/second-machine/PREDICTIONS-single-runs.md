# The paper's single runs, repeated on two other machines: predictions
Written December 28, 2026, 17:38 (US Eastern), before any of these runs. No result of the order test (PREDICTIONS.md) had been read.

**What runs.** Two results of the paper rest on one run per cell and say so: the server whose size is wrongly known (groups wrong0 to wrong5) and the column with only the minimum limit raised (in gw0 to gw5). All twelve groups run unchanged on GitHub's 4-core Linux machines, x86 and ARM, one run each, Envoy 1.40.2. `judge_single.py` judges. A group whose load generator was ever more than 300 ms late is void and is run once more; both are kept. The third set of single runs, the cloud provider's settings for a server of 500, needs a faster load generator than these machines have and is not repeated here.

| | Prediction, on each machine | Confidence |
|---|---|---|
| W1 | 128 workers: each fixed limit refuses within 2 points of the published value at 70% load, 9 of 9 cells | 88% |
| W2 | 128 workers: the adaptive setting refuses at most 1.5% at 70% load and does at least 88% useful work at 150%, on all three services | 78% |
| W3 | 32 workers: no setting refuses more than 0.5% at 70% load | 86% |
| W4 | 32 workers: every setting does at least 95% useful work at 150% load | 84% |
| G1 | Defaults: refused within 20% of the calculated value on 7 of 7 services | 72% |
| G2 | Only the minimum limit raised to 51: also within 20% of the calculated value on 7 of 7, so it does not help | 72% |
| G3 | Both raised to 51: at most 0.2% refused on 7 of 7 | 82% |
| V | No group is void | 55% |

If W1 to W4 or G1 to G3 fail, the paper's table is corrected with both values.
