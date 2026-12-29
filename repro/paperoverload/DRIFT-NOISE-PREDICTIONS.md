# Does the climb end when response times vary a lot? Predictions
Written December 29, 2026, 12:11, before any run longer than six hours. Known: the six-hour runs in [drift-6h.txt](drift-6h.txt), where at sigma 1.0 the limit slows down and averages 216 in the last ten minutes.

[DRIFT-PREDICTIONS.md](DRIFT-PREDICTIONS.md) treats the window mean as exact. It is an average of n response times, so it carries relative noise e = c / sqrt(n), with c the coefficient of variation of the service time and n the requests completed per window (workers / mean service time, for one-second windows of a full server). The gradient is capped at 1: a reading above the baseline lowers the limit, a reading below it does not raise it more. So noise costs the limit l an average of l e / sqrt(2 pi) places when there is no other gap. The climb ends where that equals the queue allowance q:

**l = q sqrt(2 pi n) / c**

It does not depend on the long window or the smoothing, which only change how long it takes to get there. The argument assumes normal, independent noise and an exact baseline.

Tolerance 1, load 150%, cap 5000, 48 simulated hours, ten seeds. "Holds" means the mean limit over the last 12 hours is within 15% of the formula.

| | Setting | Formula | Confidence |
|---|---|---|---|
| N1 | sigma 1.0 | 216 | 50% (already reached after six hours) |
| N2 | sigma 1.0, allowance 8 | 433 | 55% |
| N3 | sigma 1.0, 128 workers | 306 | 55% |
| N4 | sigma 1.0, long window 1200 | 216 | 50% |
| N5 | sigma 1.0, smoothing 0.1 | 216 | 50% |
| N6 | sigma 0.5 | 532 | 55% |

Run: `go run ./repro/paperoverload -level`. For sigma 0.25 the formula gives 1117, which would take days to reach.

## Outcome
N1, N3, N4, N5 and N6 held; **N2 failed** ([levels.txt](levels.txt)).

| | Setting | Formula | Mean limit, hours 36-48 | Difference |
|---|---|---|---|---|
| N1 | sigma 1.0 | 216 | 240 | +11% |
| N2 | sigma 1.0, allowance 8 | 433 | 509 | +18% |
| N3 | sigma 1.0, 128 workers | 306 | 332 | +9% |
| N4 | sigma 1.0, long window 1200 | 216 | 240 | +11% |
| N5 | sigma 1.0, smoothing 0.1 | 216 | 245 | +13% |
| N6 | sigma 0.5 | 532 | 595 | +12% |

So the climb does end when response times vary, the long window and the smoothing do not move the level, and the formula finds it 9 to 18% too low each time. 

**Not a new formula** (added the same day). It is the fixed point E* = q / E[1 - g] of section 4 of the preprint, written there for a service that is not overloaded, with normal noise put in. It carries over because on a full server the recent value and the baseline are both proportional to the limit, so the proportion cancels in the gradient. Computed from the real distribution of the mean of n lognormal values instead of a normal one, it gives 230 for N1, N4 and N5, 461 for N2, 319 for N3 and 543 for N6. The simulated levels are 4 to 10% above that; for the cause see below.

 The level is no protection: at sigma 1.0 it is 3.8 times the number of workers, at sigma 0.5 more than nine times.

## Why the levels are higher: predictions
Written December 29, 13:21, before the run. A check of the draft pointed out that the fixed point above assumes a window mean as noisy as that of independent requests, while on a full server consecutive requests share most of their waiting; its own short runs had 7 to 14% less noise. [windownoise](windownoise/main.go) measures that noise at a fixed limit, solves the fixed point with it, and then runs the closed loop from there.
- W1 (90%): the noise is 5 to 16% below that of independent requests in all four settings (N1, N2, N3, N6).
- W2 (85%): the closed loop of this separate program settles within 2% of the levels above (240, 509, 332, 595).
- W3 (75%): the fixed point with the measured noise is 1 to 8% above those levels, so the true ones lie between the two calculations.

**Outcome** ([window-noise.txt](window-noise.txt)): W1 and W3 held, **W2 failed**.

| | Noise, independent requests | Noise, full server | Fixed point, independent | Fixed point, full server | Settled level above | Closed loop here |
|---|---|---|---|---|---|---|
| N1 | 4.63% | 4.14% | 230 | 256 | 240 | 247 |
| N2 | 4.63% | 3.90% | 461 | 541 | 509 | 518 |
| N3 | 3.28% | 2.98% | 319 | 349 | 332 | 340 |
| N6 | 1.88% | 1.61% | 543 | 638 | 595 | 616 |

The noise is 9 to 16% lower on a full server, which is why the levels lie above the first calculation. With the measured noise the calculation is 5 to 7% too high, so the levels lie between the two. The closed loop of this simpler program (always exactly full, no arrivals) settled 2 to 4% above the library's; 2% was allowed. What makes up the rest was not looked for.
