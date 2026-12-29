# Does the window mean still protect the server when the overload is real?

`../papersim` shows that a Gradient2 limiter fed the window mean avoids false rejections. This checks the other side: 30 minutes at 70% load, 60 minutes of overload, 30 minutes at 70% again. Same simulator, same library code, 10 seeds. A simulation. [A shorter version on a real server](../paperoverload-server) gave matching results.

**At tolerance 1: at first, and less and less the longer it lasts** (corrected December 29, 2026; this page first said "yes", from an average over minutes 10 to 60). The mean-fed limit climbs for the whole six hours simulated, at a steady rate at sigma 0.25 and more and more slowly at sigma 1.0, so the queue and the response time grow with it. Median response time of admitted requests, in multiples of the unloaded median, cap 1000, mean of 10 seeds:

| | first 10 min | last 10 min of 1 h | last 10 min of 3 h | last 10 min of 6 h |
|---|---|---|---|---|
| Arrivals at 150%, sigma 0.25 / 0.5 / 1.0 | 1.2 / 1.2 / 1.2 | 1.8 / 1.8 / 2.1 | 3.3 / 3.4 / 3.7 | 5.5 / 5.5 / 4.9 |
| Half the workers lost, same sigmas | 1.3 / 1.4 / 1.5 | 2.5 / 2.7 / 3.3 | 5.5 / 5.8 / 6.2 | 9.9 / 9.5 / 7.8 |

The server stays fully used throughout, and the median returns to normal once the overload ends. If an overload can last for hours, a cap near what the server can run at once is needed at tolerance 1 too. Every ten minutes: [drift-1h.txt](drift-1h.txt), [drift-6h.txt](drift-6h.txt) (`go run ./repro/paperoverload -drift 6`).

**How fast it climbs can be calculated.** With smoothing s, queue allowance q, tolerance k and T = (longWindow - 1) / 2, per update while the server is full:

- tolerance 1: the limit gains s q / (1 + s T), about 2q / longWindow. With the defaults that is 47 places an hour, whatever the load, the number of workers or the mean service time.
- tolerance above 1: it grows exponentially at a rate close to (k - 1) / T, until it gains s q per update, and from then on by that amount. At tolerance 1.5 it doubles in about seven minutes, up to 48 places a minute.

This is for response times that vary little: simulated climbs at sigma 0.25 were within 3% of it in all 20 settings tried. On the [real server](../paperoverload-server) the limit gained 46.0 and 46.7 places an hour at sigma 0.5 and tolerance 1, but 42.7 and 44.0 at sigma 1.0. The gradient cannot exceed 1, so noise in the readings can only slow the climb. In 48 simulated hours with a cap of 5000 it ended at a limit of 240 at sigma 1.0 and 595 at sigma 0.5, 3.8 and 9.3 times the number of workers ([the fixed point derived in the preprint puts it 4 to 10% lower](DRIFT-NOISE-PREDICTIONS.md)). Getting there took four rounds of predictions, and five of the 19 predictions made in the three clean ones failed: [DRIFT-PREDICTIONS.md](DRIFT-PREDICTIONS.md). [Netflix/concurrency-limits#244](https://github.com/Netflix/concurrency-limits/issues/244) (carrollco) had already described that the baseline learns the overload and that a limit whose gradient is 1 gains s q per update. The speed before that point is what is added.

At tolerance 2.0, fed the mean, the limit is at its cap within 30 minutes, whether that is 200 or 1000 (median 239 and 1241 ms at sigma 0.5, against 71 ms unloaded). Fed the minimum it gets there within the hour: [tolerance-2.txt](tolerance-2.txt) (`-drift 1 -tol 2 -cap 200 -fed mean`).

**When requests get heavier without an overload, tolerance 1 is too low, also with the mean.** Service times 1.4 times as long, load from 50% to 70%: 26% rejected in the first ten minutes at tolerance 1, nothing at 1.5 and 2.0. Built up over 30 or 60 minutes instead, the same change causes no rejection: [SHIFT-PREDICTIONS.md](SHIFT-PREDICTIONS.md).

Averages over the hour, arrivals at 150% of capacity, lognormal service times:

| Sigma | Fed the | Useful work, 10-60 min | Median response, 2-10 min | Median response, 10-60 min | Unloaded median |
|---|---|---|---|---|---|
| 0.25 | minimum | 100.0% | 85 ms | 96 ms | 78 ms |
| 0.25 | mean | 100.0% | 90 ms | 119 ms | 78 ms |
| 0.5 | minimum | 76.7% | 71 ms | 71 ms | 71 ms |
| 0.5 | mean | 100.0% | 83 ms | 112 ms | 71 ms |
| 1.0 | minimum | 31.4% | 49 ms | 49 ms | 49 ms |
| 1.0 | mean | 100.0% | 60 ms | 87 ms | 49 ms |

At sigma 0.5 and 1.0 the minimum answers faster because it leaves part of the server idle; at sigma 0.25 it keeps the server full and is simply faster. With half the workers lost and arrivals unchanged, the mean kept useful work at 99.7% or more from 30 seconds on, and the median at 130 to 160 ms from 10 to 60 minutes. The minimum did better there at sigma 0.25 and 0.5: 99.3% or more useful work at 127 and 81 ms. After the overload the mean-fed limiter rejected nothing.

**At tolerance 1.5, only the cap protects.** The long average slowly learns the queue as normal, so the limit climbs to its cap:

| Cap | Mean-fed median response, 10-60 min, arrivals at 150% | Half the workers lost |
|---|---|---|
| 200 (library default) | 218 to 245 ms | 467 to 492 ms |
| 1000 | 1,180 to 1,232 ms | 2,288 to 2,459 ms |

The minimum drifts the same way at tolerance 1.5 when the spread is small (sigma 0.25 and 0.5). The same drift exists at tolerance 1 but is slow: the mean-fed limit went from about 76 to 98 on average within the hour.

The drift is known. For the Java original, [Netflix/concurrency-limits#244](https://github.com/Netflix/concurrency-limits/issues/244) explains it for any lasting overload (December 2, 2026), and [#137](https://github.com/Netflix/concurrency-limits/issues/137) reported the case of a constant timeout in 2019. What this folder adds is how fast and how far it goes in one setup, and that a limiter fed the minimum drifts too when its noise is small.

So a higher tolerance removes false rejections, but it needs a cap close to what the server can run at once.

[Predictions](PREDICTIONS.md), written before the runs: all six held. [Full output](output.txt), including both caps at tolerance 1 and the first two minutes. At sigma 0.5 the minimum-fed limiter rejects 19.6% before the overload, more than the 13.3% of the four-hour runs in papersim, because its limit wanders slowly and these runs are shorter.

Run: `go run ./repro/paperoverload` (about a minute on a ten-core laptop).
