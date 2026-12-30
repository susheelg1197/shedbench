# DataHub's adaptive capacity limits: single requests against a window average

DataHub's metadata service (GMS) builds one Netflix `Gradient2Limit` per capacity rule and gives it every request's latency (`AdaptiveCapacityLimiter`, read at master 1af8e25, December 29, 2026). The feature is off by default. These programs run the library's own classes (v0.5.3) in simulated time with the bundled GraphQL pool settings (start 100, minimum 20, maximum 2000) on a server that can run 200 requests at once.

Requests refused although the server was never overloaded, minutes 10 to 70, mean of five runs:

| In flight on average | Latency spread (lognormal sigma) | every request | `WindowedLimit`, window of 1 to 30 s |
|---|---|---|---|
| up to 20 | 0.5 or 1.0 | 0% | not run |
| 30 | 0.5 | 3.5% | 0% |
| 30 | 1.0 | 34% | 0% |
| 60 | 0.5 | 38% | 0% |
| 60 | 1.0 | 65% | 0% |

With latencies of 29 interfaces and functions from two public traces, 60 in flight: 13 of 29 lost about 2 to 65% without the window, none with it ([trace_results.txt](trace_results.txt)).

**What the window costs.** After a start or a sudden rise the limit grows more slowly, and with the library's default window of one second a pool of very slow requests never fills a window and stays at its minimum ([slow_results.txt](slow_results.txt)). A window of up to 30 seconds avoids that. In a long overload the limit climbs to its maximum ([the parent page](../README.md)).

**Predictions** were written before the runs: [PREDICTIONS.md](PREDICTIONS.md). Three of the first eight failed. The trace runs were repeated with the 30-second maximum; the output is identical.

Run: `./run.sh DataHub`, `./run.sh Slow`, or `./run.sh DataHubTrace ALIBABA.csv AZURE.csv`. `low_results.txt` is DataHub.java with 10 to 25 in flight. Simulation only, independent latencies; no DataHub server was measured.
