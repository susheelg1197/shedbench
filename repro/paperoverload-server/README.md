# The overload of ../paperoverload, on a real server

`../paperoverload` is a simulation. This runs a shorter version of it for real: a Go net/http server with 64 workers behind the library's own middleware and `DefaultLimiter` (go-concurrency-limits v1.0.2), and a separate client process. Five minutes at 70% load, twenty at 150%, five at 70%. Two seeds, sixteen runs, eight side by side on one laptop. The simulator ran the same schedule first ([simulated.txt](simulated.txt)).

**The server behaves as the simulation said.** For the limiter fed the mean, every rejection rate from 30 seconds on is within 2 points of the simulated one, and every median from 10 to 20 minutes is within 5 ms of it.

From 10 to 20 minutes into the overload, both seeds, simulated value in brackets:

| Sigma | Fed, tolerance, cap | Rejected % | Useful work % | Median ms | Unloaded median ms |
|---|---|---|---|---|---|
| 0.5 | mean, 1.0, 200 | 33.3, 33.5 (33.4) | 100.0, 100.0 (100) | 92, 91 (91) | 71 |
| 0.5 | mean, 1.5, 200 | 33.3, 33.5 (33.4) | 100.0, 100.0 (100) | 239, 240 (239) | 71 |
| 0.5 | mean, 1.5, 1000 | 33.3, 33.5 (33.3) | 100.0, 100.0 (100) | 551, 550 (550) | 71 |
| 0.5 | min, 1.0, 200 | 48.2, 50.1 (52) | 77.8, 75.1 (72) | 72, 71 (71) | 71 |
| 1.0 | mean, 1.0, 200 | 33.3, 33.7 (33.4) | 100.0, 100.0 (100) | 68, 67 (68) | 49 |
| 1.0 | mean, 1.5, 200 | 33.3, 33.7 (33.4) | 100.0, 100.0 (100) | 219, 220 (219) | 49 |
| 1.0 | mean, 1.5, 1000 | 33.2, 33.7 (33.3) | 100.0, 100.0 (100) | 489, 486 (490) | 49 |
| 1.0 | min, 1.0, 200 | 78.7, 79.2 (79.2) | 32.0, 31.3 (31.3) | 49, 49 (49) | 49 |

- At tolerance 1 the limiter fed the mean keeps the server fully used, and the median rises by about 30 to 40% in these twenty minutes.
- At tolerance 1.5 it is the cap that protects. With a cap of 1000 the median went from about 210 to 230 ms between minutes 2 and 10 to about 490 to 550 ms after that. The hour-long simulation reaches more than one second.
- At sigma 0.5 the limiter fed the minimum differs most from the simulated average. Its limit wanders, so single runs differ: in the last three minutes, back at 70% load, one run still rejected 47.6% and the other 6.4%. The first is above the range of the simulator's ten seeds (0.5 to 41.5%).

The drift at tolerance 1.5 was reported before: Netflix/concurrency-limits [#244](https://github.com/Netflix/concurrency-limits/issues/244) and [#137](https://github.com/Netflix/concurrency-limits/issues/137).

How fast the limit climbs was then calculated for eight settings and measured with new runs: all within 5% ([predictions and outcome](DRIFT-PREDICTIONS.md), [figure](climb.pdf) by drift_plot.py).

Limits: one laptop, loopback, sleeping workers whose speed does not depend on load, a step in arrivals, two seeds.

[Predictions](PREDICTIONS.md), written before the runs: all five held, no run discarded (the client was never more than 58 ms late, no errors). [Full output](output.txt). To judge them again: `python3 judge.py`.

Run: `../paperserver/setup.sh`, then `go build -o overloadserver . && ./run.sh "$PWD/overloadserver"` (about an hour, on an otherwise idle machine).
