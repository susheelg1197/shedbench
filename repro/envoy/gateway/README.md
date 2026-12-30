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

## Open WebSockets (`websocket/`, one run)
Three open sockets, and 200 ordinary requests to the same route one after another: all 200 rejected with `{}`, none with 500 and 50. After the sockets closed: none of 100 in both.

## The settings themselves (`load/`, one run)
150 requests/s for 30 s: without a policy 0 of 4,480 rejected, `{}` 234, 500 and 50 0, `maxConcurrencyLimit: 2` 3,904.

## Forecasts
Written before the runs (`PREDICTIONS*.md` in the folders). Three missed: one connection was closed after 49 s, one second before the forecast range; the healthy route with a shared limit was expected to lose over 30%, and three requests held open by the backend were expected to block their route for 20 s; Envoy's 15 s route timeout ended them after about 10.

## Limits
Short runs that start with a measurement, so the percentages are not steady rates. One backend instance, one Envoy, even response times. The two sides of a comparison ran on different machines.
