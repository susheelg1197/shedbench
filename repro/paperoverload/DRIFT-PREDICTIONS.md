# How fast does the limit climb during an overload? A formula, and predictions
Written December 29, 2026, 11:58 (US Eastern), before any run with changed settings. Known then: with the defaults and tolerance 1 the limit gained about 46 places an hour ([drift-6h.txt](drift-6h.txt)). So the first row below is not a test; the others are.

That the baseline learns the overload, and that the limit then grows by its allowance, is described in [Netflix/concurrency-limits#244](https://github.com/Netflix/concurrency-limits/issues/244) (carrollco, December 2026). What is added here is the speed when the baseline is still catching up.

**The argument.** While the server is full, the response time is the limit times a constant (Little's law). The long average trails a steady climb by T = (longWindow - 1) / 2 updates. So if the limit l climbs by v per update, the gradient is g = tolerance x (l - vT) / l, as long as that is below 1. The library sets v = s (q + l (g - 1)), with s the smoothing and q the queue allowance. Solving for v:

- tolerance 1: **v = s q / (1 + s T)** per update. It does not depend on the limit, the number of workers, the load or the service time. For a long window much larger than 1/s it is about 2q / longWindow.
- tolerance k above 1: v = s (q + (k - 1) l) / (1 + s k T), so the limit grows exponentially.

One update a second here. "Holds" means the mean of ten seeds is within 10% of the formula (15% for the two times).

| | Setting changed | Formula | Confidence |
|---|---|---|---|
| (known) | none | 47.3 places an hour | |
| D1 | queue allowance 8 instead of 4 | 94.6 | 85% |
| D2 | long window 1200 instead of 600 | 23.8 | 85% |
| D3 | long window 300 | 93.2 | 82% |
| D4 | smoothing 0.1 instead of 0.2: almost no change | 46.5 | 82% |
| D5 | 128 workers instead of 64: no change | 47.3 | 82% |
| D6 | load 200% instead of 150%: no change | 47.3 | 85% |
| D7 | tolerance 1.2: minutes from a limit of 100 to 500 | 44.5 | 65% |
| D8 | tolerance 1.5: minutes from 100 to 500 | 23.4 | 60% |

Run: `go run ./repro/paperoverload -rate`. Lognormal service times, sigma 0.25, mean 80 ms, three hours of overload. A simulation.

## Outcome of the first round
D1 to D7 held, D8 failed ([rates-round1.txt](rates-round1.txt)). At tolerance 1 all seven runs, the known one included, were within 2% of the formula. At tolerance 1.2 the time was 15% shorter than calculated, just inside the line; at 1.5 it was 32% shorter. Cause: the argument took the lag of the long average as that of a steady climb, and at a tolerance above 1 the climb is exponential.

## The corrected formula
Without that shortcut the two equations are linear while the server is full and the gradient is below 1. With L the long average expressed as a limit:

l' = s (q + k L - l),   L' = (l - L) / T

- k = 1: the same v = s q / (1 + s T) as before.
- k > 1: l + q/(k - 1) grows as exp(r t), with r = [ sqrt((s + 1/T)^2 + 4 s (k - 1) / T) - (s + 1/T) ] / 2. For a long window this is close to (k - 1) / T: at the defaults and tolerance 1.5 the limit doubles about every seven minutes.

## Second round: not a clean test
The program with this formula was pushed at 12:03 (commit 9809c17) and then run, but this page was not updated before the run as intended. Time from a limit of 100 to 500 ([rates-round2.txt](rates-round2.txt)): four of five new settings were within 10% of the formula. The fifth, a long window of 300, took 10 minutes against 8.1 (+24%). Times were read in whole minutes and included the start of the overload, when the limit is not yet on this curve.

## Third round
Written December 29, 2026, 12:04, before the runs. Measured from a limit of 300 to 900, interpolated between minutes, so that neither the start nor the rounding plays a part. F1 to F4 repeat settings of the second round; F5 to F7 are new. "Holds" means within 10%.

| | Setting | Formula, minutes from 300 to 900 | Confidence |
|---|---|---|---|
| F1 | tolerance 1.1 | 51.7 | 88% |
| F2 | tolerance 2.0 | 5.6 | 72% |
| F3 | tolerance 1.5, long window 1200 | 21.9 | 88% |
| F4 | tolerance 1.5, long window 300 | 5.7 | 72% |
| F5 | tolerance 1.3 | 18.2 | 88% |
| F6 | tolerance 1.5, smoothing 0.1 | 11.3 | 80% |
| F7 | tolerance 1.5, 128 workers | 11.1 | 85% |

## Outcome of the third round
F1, F3 and F5 held (within 4%). **F2, F4, F6 and F7 failed**: 12.5, 12.5, 25.0 and 13.6 minutes, all slower than calculated ([rates-round3.txt](rates-round3.txt)). One cause, stated above as a condition and then not checked: the gradient cannot exceed 1, so the limit never gains more than s q per update, 0.8 places with the defaults. The exponential reaches that speed at a limit of s q / r - q / (k - 1), which is 483 at the defaults and tolerance 1.5. From there the climb is a straight line. With that, all eight settings above tolerance 1 are within 4%, after the fact.

## Fourth round
Written December 29, 2026, 12:07, before the runs, on settings not used so far. Exponential up to that limit, then s q per update. "Holds" means within 10%.

| | Setting | Straight line from | Formula, minutes from 300 to 900 | Confidence |
|---|---|---|---|---|
| G1 | tolerance 1.5, allowance 8 | 966 | 10.9 | 90% |
| G2 | tolerance 1.5, allowance 2 | 242 | 25.0 | 90% |
| G3 | tolerance 1.3, smoothing 0.1 | 403 | 25.6 | 88% |
| G4 | tolerance 2.0, long window 1200, allowance 6 | 725 | 11.3 | 85% |

## Outcome of the fourth round
All four held, within 2% ([rates.txt](rates.txt)). The count over the rounds: 7 of 8, then a round that was not a clean test, then 3 of 7, then 4 of 4.
