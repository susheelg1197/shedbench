# Does Envoy need a backend overload signal? Verdict: no. Kill the new-signal proposal.

Written 2026-12-26. Nothing was posted. Envoy source read at `3354616d0acbf2f9c40654978d1c12bef4be5b10`; PR 47989 at `8779f4bb`.

- **The hint result does not survive a fair baseline.** The 66% compared a hint with one latency controller at the client. An Envoy next to the backend with an ordinary `max_requests` limit gives us 90% in the same case, with no new code. The gradient controller Envoy already ships gives 61%.
- **Kill rules K1, K2 and K4 fired.** No signal design survived the shared-backend cases.
- **What is left** is a small docs note. `proposal.md` drafts it. It is not a feature.
- **Our own public comment is now too strong.** On Dec 21 we wrote that the in-between case "needs the backend signal". It does not. A correction is drafted at the end; it is not posted.

## Odds (judgement, not measured)
| | accepted for discussion | merged within 12 months |
|---|---|---|
| New backend signal or filter | 35% | 3% |
| Docs note in `proposal.md` | 50% | 35% |

A new extension needs a maintainer sponsor and two reviewers (EXTENSION_POLICY.md). tonya11en is open to "different load shedding approaches", but #44686, a larger proposal in the same area, has had no maintainer decision since April. A docs change under 100 lines needs no prior issue (CONTRIBUTING.md), so the note could go straight to a PR once #47989 merges.

## 1. Has it been done?
In Envoy: not built, not rejected, and not proposed as its own issue that I could find. Closest:

| what | relation |
|---|---|
| [#47989 review, Dec 21](https://github.com/envoyproxy/envoy/pull/47989#pullrequestreview-6448313482) | tonya11en: "The only real way I see to fix this problem is via some ORCA load metric or in-band header", but not in this filter |
| [#6614 ORCA](https://github.com/envoyproxy/envoy/issues/6614), [CSWRR #35905](https://github.com/envoyproxy/envoy/pull/35905), [load-aware locality #43784](https://github.com/envoyproxy/envoy/pull/43784) | backend load reports are parsed and used to choose hosts, never to refuse requests |
| [#49320 ORCA reporter](https://github.com/envoyproxy/envoy/pull/49320) (merged Nov 2026) | a sidecar can already send CPU and memory use for an app that reports nothing |
| [#44686](https://github.com/envoyproxy/envoy/issues/44686) (open) | latency callbacks for load balancing, not shedding |
| [#9658 admission control](https://github.com/envoyproxy/envoy/issues/9658) | sheds at the client from the backend's own errors; already the SRE-book answer |
| `drop_overload` in EDS ([#30827](https://github.com/envoyproxy/envoy/pull/30827)) plus load reports carrying ORCA metrics | a control plane can already close this loop, slowly |
| Overload manager, [#45993 priority shedding](https://github.com/envoyproxy/envoy/issues/45993) | triggers on Envoy's own resources, not the upstream's |

Outside Envoy the idea is old:
- [RFC 7339](https://www.rfc-editor.org/rfc/rfc7339) (SIP) has the server send a reduction percentage with a validity time and sequence number.
- 3GPP TS 29.500 has an overload header (`3gpp-Sbi-Oci`) with a reduction metric and validity period.
- [Breakwater](https://www.usenix.org/conference/osdi20/presentation/cho) sends credits based on queueing delay. DAGOR, [TopFull](https://ina.kaist.ac.kr/projects/topfull) and [Rajomon](https://www.usenix.org/conference/nsdi25/presentation/xing) are later or related overload controls. [Aequitas](https://research.google/pubs/aequitas-admission-control-for-latency-critical-rpcs-in-datacenters/) is sender-side and uses network latency.
- gRPC carries ORCA reports (gRFC A51) for load balancing. I found no gRFC that throttles on them.

Patents: a light keyword search, not a legal opinion. Seen: US11765618 (load or overload information in an HTTP response header between proxies, 3GPP), EP2425592 (server-sent overload restrictions), US12081442 (Aequitas). Anyone reviving a signal should have these read.

Search limits: GitHub search and public web only. Slack, mailing lists and the ORCA Google Docs were not read.

## 2. What latency alone cannot solve
- Response time = waiting + work. A controller sees only the sum. If it doubles, "queue formed" calls for a lower limit and "work got slower" calls for a new baseline. The same observations fit both.
- A cut in our own limit can separate them only if we cause most of the queue. On a shared backend our cut barely moves the wait.
- Something that can see the queue must decide. That can be the backend's own refusal; it need not be a new signal. This step was missing in our earlier argument.

Credit in the thread: anton-oai said on Dec 2 that RTT alone cannot tell the two apart, and proposed a response header on Dec 16. carrollco measured the runaway on Dec 2 and proposed treating waiting and slower work differently on Dec 7. tonya11en had raised the baseline feedback on Nov 27. All of them predate our work.

## 3. Simulation
One 64-worker backend, 80 ms requests, 1 s timeout, 10 seeds. Our goodput, % of offered. Full tables with ranges, latency and fairness are in `results/`; predictions and kill rules, with times, are in `PREDICTIONS.md`.

| design | own 2x (max 50) | others: 0.3 ours + 0.8 (max about 91) | others alone 1.5x | 10 proxies 2x (max 50) | half the proxies ignore it (max 50) | healthy at 95% load | backend 2.5x slower |
|---|---|---|---|---|---|---|---|
| nothing | 0.0 | 5.2 | 0.0 | 0.0 | 0.0 | 99.9 | 99.0 |
| fixed limit at clients | 49.9 | 66.2 | 0.0 | 45.2 | 7.9 | 98.4 | 98.7 |
| gradient at clients | 48.1 | 61.1 | 0.0 | 43.7 | 2.1 | 96.6 | 93.2 |
| admission control only (sees timeouts) | 28.1 | 46.4 | 0.0 | 28.1 | 0.7 | 99.9 | 99.0 |
| **backend 503** | 48.9 | **90.6** | 54.5 | 48.9 | 48.9 | 99.9 | 98.9 |
| **backend 503 + admission control** | 49.5 | 88.3 | 36.1 | 49.4 | 49.3 | 99.9 | 98.9 |
| **Envoy next to backend, limit 80** | **50.0** | 90.1 | **55.5** | **49.9** | **50.0** | 98.4 | 98.7 |
| flag, counted by admission control | 41.7 | 55.6 | 0.0 | 40.5 | 0.6 | 95.8 | 97.1 |
| flag, own controller | 46.3 | 51.9 | 0.0 | 46.4 | 0.3 | 96.6 | 97.6 |
| queue-delay report | 44.5 | 52.2 | 0.0 | 44.7 | 0.6 | 98.7 | 97.7 |
| utilisation report | 44.9 | 33.2 | 0.0 | 44.9 | 0.1 | 94.5 | 98.2 |
| backend-computed reduction (RFC 7339 style) | 42.7 | 52.5 | 0.0 | 42.9 | 0.4 | 98.5 | 98.6 |
| credit / limit report | 49.9 | 51.0 | 0.0 | 35.8 | 10.6 | 95.7 | 97.6 |

These runs last 400 s. EWMA (PR 47989) looks fine at that length (49.9 and 66.2) but over 2 h falls to 9.1 and 5.1, matching the runaway carrollco reported and our published collapse. Beside the backend it still falls, to 9.6 and 26.9. In the slower-backend case it refused 89% for the first minutes.

**Fairness.** Jain index across 10 unequal proxies: 1.000 for both 503 designs and the sidecar limit, 0.997 flag, 0.960 queue delay, 0.795 credits (largest proxy 18%, smallest 100%).

**Faults, 10 proxies at 2x (goodput; 503 + admission control is 49.4-49.5 in all of them):**

| | flag, own controller | queue delay | utilisation | reduction | credit |
|---|---|---|---|---|---|
| no fault | 46.4 | 44.7 | 44.9 | 42.9 | 35.8 |
| reports 5 s late | 36.9 | 29.6 | 18.3 | 22.8 | 35.8 |
| 90% missing | 46.6 | 44.8 | 44.9 | 9.5 | 35.9 |
| always says healthy | 36.3 | 33.5 | 5.9 | 0.0 | 0.0 |
| never reports | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| own timeouts not counted | 41.7 [0-46.6] | 31.2 [0-45.2] | 0.0 | 42.9 | 35.8 |

- A backend that wrongly or maliciously always says "overloaded" costs 80% of healthy traffic (the cap), and 98% with credits. One liar among four hosts costs 80% with averaged queue delay, 25% with reduction, 21% with flag + admission control, and nothing with a majority-flag rule.
- In-band reports go blind in a collapse, because late responses are never read.

**Where the no-new-code options fail:**
- Backend 503 alone collapses if each rejection costs half a request (0.2% at 2x). Admission control brings it to 37.3%; adding a flag, 47.4%. The Envoy limit gets 49.9%, because the backend does no work for a refusal.
- At 4x load with rejections costing 0.2 or more, queue delay (23.3) beats 503 + admission control (19.8, or 13.1 at 0.5). The Envoy limit gets 25.0. The flag's own controller collapsed in some seeds there (0-23.8).
- The limit must be roughly right: 80 to 640 work, 48 costs 26% of capacity, 1280 fails like no limit. Envoy's default `max_requests` is 1024.
- Admission control punishes the polite: with half the proxies passive, they got 60% and the controlled ones 38%.

**Failed predictions:** P1 (signals reached 33-56% in the shared case, not over 60%; EWMA had not collapsed yet at 400 s); P6 (flag + admission control was 8-9 points below, not over 10); P7 in part and P8 in part (queue-delay designs refused 0.4-4%, not under 1%); P9 in part (queue delay was worst for late joiners, but utilisation was close to fair); P12 in part (flag + admission control still sees timeouts, 28%, not 0%); R5 (the flag also helps at 2x when rejecting is costly, and by only 4 points at 4x and cost 0.2). The rest held.

**Kill rules:** K1 fired: 503 + admission control is within 0.4 points of the best signal, or ahead, in every main overload scenario, and refuses nothing in the healthy ones. K2 removed every signal design (shared and half-passive cases). So K4: no signal proposal. The costly-rejection exception above came from the cost set, outside K1's scenarios.

## 4. If a maintainer names a case where nothing can reject
- **Minimum signal:** one overloaded bit, on top of 503s, for a backend whose rejections are expensive. For a backend that cannot reject at all, a queue-delay report is steadier than the bit at 4x load, but neither works unless every client listens.
- **Carrier:** the existing `endpoint-load-metrics` header or trailer, as a `named_metrics` entry or `application_utilization` over a threshold.
- **Config sketch:** a new member beside `success_criteria` in the admission control filter's `evaluation_criteria` oneof: metric name and threshold. A 200 over the threshold counts as a failure.
- **Absent, stale or broken report:** count the response by status code, as today. The filter keeps a sliding window (30 s by default), so old reports age out. `max_rejection_probability` (80%) bounds a lying backend.
- **Files:** `api/envoy/extensions/filters/http/admission_control/v3/admission_control.proto`; in `source/extensions/filters/http/admission_control/`: `config.cc`, `admission_control.cc`, `evaluators/response_evaluator.h` (it sees only status codes now) and a new evaluator; tests; docs. Reuse `source/common/orca/orca_parser.h`. No router change: the filter sees the headers itself.
- **For the docs note instead:** `docs/root/configuration/http/http_filters/adaptive_concurrency_filter.rst`, "Limitations".

## 5. Limits
- Simulation only, no Envoy build. One backend, FIFO, no retries, one worker thread per proxy (the real admission filter keeps a window per thread).
- "503" means the backend can reject at 2% of a request's cost unless stated. A backend that cannot shed, with no Envoy beside it, is not helped.
- Signal controllers use one untuned setting each, so a few points between them mean little. The shared-backend gap is structural: a proxy that gives way alone can get at most about 67%.
- Designs `sidecar*` and the limit sweep were added after seeing early results (PREDICTIONS.md, rounds 2 and 3).
- The gradient port has no separate check against Envoy's code.

## Run it
`./run.sh` re-runs every set except the 2-hour one and compares with the saved output; `./run.sh all` adds it. Needs Go 1.22 or later.

Written with an AI assistant, which also ran the simulations.
