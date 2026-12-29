# How fast the limit climbs, on a real server: predictions
Written December 29, 2026, 12:14, after a two-minute trial of the program and before any full run.

[../paperoverload/DRIFT-PREDICTIONS.md](../paperoverload/DRIFT-PREDICTIONS.md) gives a formula for the climb of the limit during an overload, [../paperoverload/DRIFT-NOISE-PREDICTIONS.md](../paperoverload/DRIFT-NOISE-PREDICTIONS.md) the correction for noisy readings. Both were tested on a simulator. The runs already published here agree at tolerance 1 (46.0 to 46.7 places an hour at sigma 0.5 against 47.3 calculated), but only for one setting and from two averages.

This time the limit is recorded every minute, and the settings are changed. Same server, client and schedule: 5 minutes at 70% load, 20 at 150%, 5 at 70%, mean-fed, two seeds, eight runs side by side. The figure to predict is the gain from the tenth minute of the run (the fifth of the overload) to the twenty-fifth (the last of the overload), 15 minutes later. The calculation starts from a limit of about 85.

| | Sigma | Tolerance | Allowance | Long window | Cap | Calculated gain, places | without noise | Confidence |
|---|---|---|---|---|---|---|---|---|
| S1 | 0.25 | 1.0 | 4 | 600 | 200 | 11.8 | 11.8 | 80% |
| S2 | 0.5 | 1.0 | 8 | 600 | 200 | 23.7 | 23.7 | 82% |
| S3 | 0.5 | 1.0 | 4 | 300 | 200 | 23.3 | 23.4 | 82% |
| S4 | 0.5 | 1.0 | 4 | 150 | 200 | 45.2 | 45.6 | 82% |
| S5 | 1.0 | 1.0 | 8 | 600 | 200 | 23.4 | 23.7 | 70% |
| S6 | 1.0 | 1.0 | 4 | 150 | 200 | 36.0 | 45.6 | 50% |
| S7 | 0.5 | 1.2 | 4 | 600 | 1000 | from the measured tenth minute | | 65% |
| S8 | 0.25 | 1.5 | 4 | 600 | 1000 | from the measured tenth minute | | 60% |

"Holds" means the mean of the two runs is within 10% of the calculated gain (15% for S6 to S8). For S7 and S8 the gain depends on where the limit is, so the calculation takes the measured limit of the tenth minute; with 90 and 140 it gives 88 and 464. The calculation is in drift_judge.py. A run counts only if the client was never more than 100 ms late and there were no errors.

## Outcome
Run on December 29, 12:18 to 1:18 PM. All eight held: the measured gains are within 5% of the calculated ones, and no run was discarded. [Output](drift.txt); `python3 drift_judge.py` prints this:

| | Calculated | Measured, mean of two runs | Difference |
|---|---|---|---|
| S1 | 11.8 | 11.8 | -1% |
| S2 | 23.7 | 23.5 | -1% |
| S3 | 23.3 | 23.2 | 0% |
| S4 | 45.2 | 44.8 | -1% |
| S5 | 23.4 | 24.2 | +4% |
| S6 | 36.0 | 37.9 | +5% |
| S7 | 97.1 | 96.1 | -1% |
| S8 | 507.9 | 503.8 | -1% |

S6 is the setting where the noise matters: without it the calculation gives 45.6. For S7 and S8 only the gain from the measured tenth minute was predicted, not the time it took to get there. The client was at most 29 ms late in the first round and 76 to 99 ms at worst in the second, when other programs ran on the machine: close to the limit of 100 ms set beforehand. One laptop, loopback, two seeds, 15 minutes of climb.
