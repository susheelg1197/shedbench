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
