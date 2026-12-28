# Does the window mean still protect the server when the overload is real?

`../papersim` shows that a Gradient2 limiter fed the window mean avoids false rejections. This checks the other side: 30 minutes at 70% load, 60 minutes of overload, 30 minutes at 70% again. Same simulator, same library code, 10 seeds. A simulation. [A shorter version on a real server](../paperoverload-server) gave matching results.

**At tolerance 1, yes.** Arrivals at 150% of capacity, lognormal service times:

| Sigma | Fed the | Useful work, 10-60 min | Median response, 2-10 min | Median response, 10-60 min | Unloaded median |
|---|---|---|---|---|---|
| 0.25 | minimum | 100.0% | 85 ms | 96 ms | 78 ms |
| 0.25 | mean | 100.0% | 90 ms | 119 ms | 78 ms |
| 0.5 | minimum | 76.7% | 71 ms | 71 ms | 71 ms |
| 0.5 | mean | 100.0% | 83 ms | 112 ms | 71 ms |
| 1.0 | minimum | 31.4% | 49 ms | 49 ms | 49 ms |
| 1.0 | mean | 100.0% | 60 ms | 87 ms | 49 ms |

The minimum answers faster only because it leaves part of the server idle. With half the workers lost and arrivals unchanged, the mean kept useful work at 99.7% or more from 30 seconds on, and the median at 130 to 160 ms from 10 to 60 minutes. After the overload the mean-fed limiter rejected nothing.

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
