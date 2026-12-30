# A long overload for Netflix's own Gradient2Limit

The Java counterpart of [paperoverload](../paperoverload): the unmodified classes of Netflix/concurrency-limits at commit 78a74b9, in simulated time. 64 workers, lognormal service times with a mean of 80 ms, 30 minutes at 70% load, 60 at 150%, 30 at 70%. Library defaults (tolerance 1.5) apart from `maxConcurrency`; five seeds.

That the limit drifts to its maximum in a long overload is known: [issue 244](https://github.com/Netflix/concurrency-limits/issues/244) explains why and [issue 137](https://github.com/Netflix/concurrency-limits/issues/137) reported a special case in 2019. This adds the size.

Median response time of admitted requests from 10 to 60 minutes into the overload, mean limit in brackets:

| Spread (sigma) | Unloaded | `WindowedLimit`, max 80 | max 200 (default) | max 1000 | No window, max 200 |
|---|---|---|---|---|---|
| 0.25 | 78 ms | 95 ms (80) | 245 ms (200) | 1,233 ms (874) | 245 ms (200) |
| 0.5 | 71 ms | 88 ms (80) | 239 ms (200) | 1,217 ms (868) | 71 ms (40) |
| 1 | 49 ms | 66 ms (80) | 219 ms (200) | 1,181 ms (845) | 49 ms (22) |

- Inside `WindowedLimit` the limit ends at `maxConcurrency` at every spread. With the default of 200 it averages 174 to 177 between minutes 2 and 10, and 200 after that. With a maximum of 1000 the median passes one second.
- The server stays fully used in all of those runs, and less than 0.1% of requests are rejected before the overload. With a maximum near the worker count (80 for 64 workers) that is still true, and the median stays 22% to 35% above the unloaded one.
- Without a window it depends on the spread. At 0.25 the limit averages 197 within the first 30 seconds. At 0.5 and 1.0 it doesn't drift, but it rejects 21% and 54% of requests at 70% load, before any overload.

So the maximum is the protection. The results behind the window match the Go port at tolerance 1.5 fed the window mean, within 1 ms.

Limits: a simulation; service times do not depend on load; the overload is a step; one server size.

[Predictions](PREDICTIONS.md), written before the run: all five held. [Full output](output.txt). Run: `./run.sh` (git and a JDK 17 or newer).

## The same class on real response times

`run-trace.sh` puts the 19 slow Alibaba interfaces of [papertrace](../papertrace) through the unmodified class: 45 requests in flight on average, no overload, response times rescaled to a mean of 80 ms, library defaults, one hour, five seeds. Given every request, it rejects more than 1% on 4 of the 19 (15% to 54%). Behind the one-second `WindowedLimit` it rejects nothing on any. [Output](output-trace.txt).

Giving it every request is common: [seven of ten public projects](USERS.md) do. Why single response times hold the limit down (each fast one cuts the long average) is explained for this library in [issue 251](https://github.com/Netflix/concurrency-limits/issues/251); [the paper](../../paper) describes the same mechanism for the Go port fed window minimums.

The same question for one project's bundled settings: [DataHub](datahub/README.md).
