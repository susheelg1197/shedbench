# The same test on two other machines: results (December 28, 2026)
Predictions: [PREDICTIONS.md](PREDICTIONS.md), published before the runs. All six held on both machines.

Requests refused (%) at 70% load, where nothing needs to be refused. Envoy 1.40.2, 15 minutes per cell, one run per machine. The filter switched off refused 0.00% in every cell.

| Service | Example, Mac | Example, x86 | Example, ARM | Recommended, Mac | Recommended, x86 | Recommended, ARM |
|---|---|---|---|---|---|---|
| A | 11.09 | 14.31 | 11.95 | 0.08 | 0.12 | 0.13 |
| B | 5.70 | 5.35 | 4.01 | 0.12 | 0.14 | 0.17 |
| C | 5.36 | 3.82 | 3.71 | 0.07 | 0.08 | 0.06 |
| D | 4.51 | 3.88 | 3.31 | 0.08 | 0.08 | 0.08 |
| E | 2.74 | 4.22 | 2.36 | 0.09 | 0.09 | 0.09 |
| H | 1.60 | 3.63 | 2.94 | 0.10 | 0.12 | 0.08 |
| I | 1.34 | 1.78 | 2.07 | 0.08 | 0.09 | 0.09 |
| J | 0.54 | 2.34 | 4.00 | 0.08 | 0.10 | 0.08 |
| Mean | 4.11 | 4.92 | 4.29 | 0.09 | 0.1 | 0.1 |

- "Example" is the configuration in Envoy's documentation; "Recommended" is 500 samples with both limits at 51 for a server of 64.
- The example's loss per service moves between runs, as it does between repeats on one machine (J: 0.54 to 4.00). Its mean was close on all three machines, and A was hit hardest on each.
- The load generator was never more than 7 ms late (149 ms on the Mac), so these runs are cleaner than the first ones.
- Machines: GitHub's 4-core runners, ubuntu-24.04 (x86) and ubuntu-24.04-arm. [Run](https://github.com/susheelg1197/shedbench/actions/runs/52399879291). Rebuild the verdicts: `python3 judge.py`.
