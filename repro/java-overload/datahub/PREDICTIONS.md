# DataHub's adaptive capacity limits (GMS): predictions
Written December 29, 2026, 12:39, before any run.

Read in datahub-project/datahub, main of Dec 29: AdaptiveCapacityLimiter builds Netflix Gradient2Limit (concurrency-limits-core 0.5.3) inside a SimpleLimiter, one per rule, no WindowedLimit, so every request is one sample. Bundled settings: default pool initial 200, min 20, max 5000; GraphQL pool initial 100, min 20, max 2000. Tolerance 1.5 (library default). Feature off by default (capacity.enabled=false).

Test: the library's own classes at tag 0.5.3, virtual time, a server with 200 workers that is never overloaded, Poisson arrivals, M requests in flight on average, mean 80 ms, 60 minutes after 10 of warm-up, 5 seeds. Response times lognormal (sigma 0.5, 1.0), and a mix: 90% of requests 20 ms, 10% 620 ms, each with sigma 0.3.

The library leaves the limit alone while fewer than half of it is in flight. So:
- G1 (85%) GraphQL pool, M = 30: under 1% rejected at every shape.
- G2 (80%) GraphQL pool, M = 60, sigma 1.0: more than 40% rejected.
- G3 (65%) GraphQL pool, M = 60, sigma 0.5: more than 20% rejected.
- G4 (85%) default pool, M = 60: under 1% at every shape (100 in flight is never reached).
- G5 (80%) default pool, M = 140, sigma 1.0: more than 60% rejected.
- G6 (70%) GraphQL pool, M = 60, mix: more than 40% rejected.
- G7 (85%) with the library's WindowedLimit around it: under 1% in all of these.
- G8 (80%) an hour of arrivals at 150% of what 200 workers can do, WindowedLimit, GraphQL pool: the limit passes 1000 within the hour, median response time more than 4 times normal.

## Outcome (12:48 PM)
Held: G2 (64.8%), G3 (37.8%), G5 (84.6%), G7, G8 (limit 2000, 638 ms against 71). **Failed: G1** (3.5% and 34.2% at M = 30: bursts do reach 50 in flight), **G4** (one of five runs fell at each lognormal shape: 5.4 and 13.0% on average), **G6** (the mix loses nothing: 90% of the requests are far below the average, so the limit grows). Library version v0.5.3; results.txt.

## Real latency shapes (written 12:51, before the run)
The same test with service times drawn from 19 Alibaba interfaces and 10 Azure functions, scaled to a mean of 80 ms, GraphQL pool, 45 and 60 in flight. An older run of the class without a window at other settings (45 in flight, start 20) rejected on 4 of 19 Alibaba interfaces.
- H1 (60%): without the window, more than 1% rejected on 3 to 10 of the 19 Alibaba interfaces at 60 in flight.
- H2 (75%): with the window, at most 1% on at least 28 of the 29.

## After the review (12:54, before the run)
The review (68/100) found two costs of the default window, both confirmed in slow_results.txt: slow small pools stick at the minimum (10 s requests, start 20: 67% refused against 0% for a narrow spread), and a slower rise after a start (16% refused in minute 1 at 140 in flight).
New variant: minWindowTime 1 s, maxWindowTime 30 s (window = twice the fastest request, between those).
- J1 (75%): the 10 s pools with start 20 and sigma 0.2 lose under 5% from minute 10 on.
- J2 (60%): the same at sigma 1.0.
- J3 (95%): rows at 0.08 s and 1 s means are within 2 points of the 1 s window from minute 10 on.

## Outcomes, 1:04 PM
H1 and H2 held (7 of 19 Alibaba, 6 of 10 Azure over 1% at 60; none with the window; that run used the default one-second cap, the same window at these latencies). J1, J2, J3 held.
