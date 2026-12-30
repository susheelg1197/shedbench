# The filter behind a gateway with several routes

Envoy's adaptive concurrency filter as a feature of Envoy Gateway: development versions of [envoyproxy/gateway#10413](https://github.com/envoyproxy/gateway/pull/10413), not released, December 29 and 30, 2026. Each run is a fresh kind cluster (Kubernetes 1.37.0) on a GitHub machine, with Envoy 1.41.0-dev and Fortio or a small Python server as the backend. Nothing here is overloaded except where it says so. `{}` means Envoy's defaults and a measurement every 60 s.

## One limit for all routes, or one per route? (`shared/`, four runs each)
A policy on the gateway with `{}`. The healthy route answers in 100 ms and gets 100 requests/s for 30 s; the other answers in 2 s and gets 20 requests/s.

| Rejected on the healthy route | One limit per policy | One per route and listener |
|---|---|---|
| alone | 4.5, 4.5, 4.6, 4.5% | 4.6, 4.6, 4.6, 4.6% |
| next to the slow route | 22.1, 22.4, 19.9, 21.7% | 3.0, 1.2, 4.6, 4.6% |

The slow route pays for it: with its own limit 77 to 78% of its requests were rejected, against 34 to 35% with the shared one. With 2 s answers, 3 at a time, one measurement of 50 requests takes about 33 s.

## Adding a route (`add-route/` one run, `add-route-wide/` two)
A filter per route changes the listener when a route is added, and Envoy starts all its limits again.

| Rejected of 990 requests on a healthy route | `{}` | `requestCount: 500`, `minConcurrency: 50` |
|---|---|---|
| first load | 138 | 0, 0 |
| again | 0 | 0, 0 |
| after adding a redirect route (no filter) | 0 | 0, 0 |
| after adding a route with the filter | 138 | 0, 0 |
| again | 0 | 0, 0 |

## An outage on another route (`outage/`, two runs each)
The gateway answers 503 itself while a route has no ready pods. An earlier version left the filter out for such a route, which changed the listener. The other route is healthy: 100 ms, 100 requests/s.

| Rejected of 990 requests on the healthy route, `{}` | Filter left out | Filter kept |
|---|---|---|
| first load | 138, 137 | 136, 138 |
| again | 0, 0 | 0, 0 |
| the other route has no pods | 136, 136 | 0, 0 |
| its pods are back | 137, 136 | 0, 0 |

Adding a route also ends open connections: an idle client connection was closed 49, 52, 56 and 61 s later, and stayed open for 100 s without a change.

## One filter per route: what does it cost? (`scale/`, four rounds on each version)
Plain Envoy, 2 workers, N routes that each enable their own filter and got 60 requests first. Averages; CPU per request is with 2,000 requests/s to one route.

| Filters | Idle CPU, % of a core (1.40.2 / 1.41.0-dev) | Memory, MB | CPU per request, µs |
|---|---|---|---|
| 0 | 0.16 / 0.15 | 66 / 67 | 157 / 243 |
| 1 | 0.20 / 0.15 | 67 / 67 | 161 / 221 |
| 100 | 0.41 / 0.39 | 68 / 68 | 156 / 225 |
| 500 | 0.71 / 0.55 | 72 / 72 | 172 / 238 |
| 2,000 | 1.86 / 1.17 | 89 / 85 | 169 / 244 |

The rounds differ by up to 70 µs per request, so a difference of 10 to 20 µs can't be told from chance. In a first version (`unused-routes-*.txt`) the filters had never served a request, and 2,000 of them used no extra idle CPU.

## Translating the settings (`translation/`, four repeats each)
Envoy Gateway's own benchmark, changed to one Gateway policy (`bench_test.go`). Average time for all routes, and the length of the listener printed as text.

| Routes | Timeout only | One filter per policy | One filter per route | Listener text, characters: timeout / per policy / per route |
|---|---|---|---|---|
| 100 | 27 ms | 33 ms | 34 ms | 7,960 / 8,742 / 96,560 |
| 1,000 | 303 ms | 358 ms | 377 ms | 7,960 / 8,742 / 893,960 |
| 3,000 | 912 ms | 1,064 ms | 1,304 ms | 7,960 / 8,742 / 2,665,960 |

## Open WebSockets (`websocket/`, one run)
Three open sockets, and 200 ordinary requests to the same route one after another: all 200 rejected with `{}`, none with 500 and 50. After the sockets closed: none of 100 in both.

## The settings themselves (`load/`, one run)
150 requests/s for 30 s: without a policy 0 of 4,480 rejected, `{}` 234, 500 and 50 0, `maxConcurrencyLimit: 2` 3,904.

## Forecasts
Written before the runs (`PREDICTIONS*.md` in the folders). Several missed: idle CPU with 2,000 filters was mostly below the forecast 2 to 15%; one connection was closed after 49 s, one second before the forecast range; the healthy route with a shared limit was expected to lose over 30%, and three requests held open by the backend were expected to block their route for 20 s; Envoy's 15 s route timeout ended them after about 10.

## Limits
Short runs that start with a measurement, so the percentages are not steady rates. One backend instance, one Envoy, even response times. The two sides of a comparison ran on different machines.
