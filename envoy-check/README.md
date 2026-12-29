# Is Envoy's adaptive concurrency filter refusing healthy traffic?

Envoy's gradient controller learns what "normal" latency is by holding traffic back for a moment and timing a few requests (the minRTT probe). On a service whose response times vary, that probe can refuse healthy requests in two ways. We measured both with unmodified Envoy 1.40.2 and response times from 19 services in Alibaba's public 2022 trace, at 70% load.

## Short answer

| Settings | Healthy requests refused at 70% load, 19 services |
|---|---|
| Envoy's defaults (`min_concurrency` 3, 50 samples, median) | at least 2% on all 19; 15 to 16% on the worst ([results](../repro/envoy/untested-twelve/RESULTS.md)) |
| The documentation's example (`min_concurrency` 50, 50 samples, 90th percentile) | more than 1% on 8 of 19 ([first run](../repro/envoy/first-run)) |
| `request_count` 500, `min_concurrency` and the minimum limit both about 80% of what the server can handle, 90th percentile | at most 0.17% on every one ([results](../repro/envoy/untested-twelve/recommended/RESULTS.md)) |

- **One setting has no default:** how often the probe runs (`interval`). Envoy refuses to start without it or a `fixed_value`. We used the documentation's 60 seconds in every row; a shorter interval probes more often.
- **Why the defaults lose requests:** only 3 requests may run while the probe measures, so the rest are refused until it ends.
- **Why the example loses requests:** the probe stops after 50 answers with 50 requests in flight. The quick answers come back first, so "normal" is learned too low, and ordinary traffic then looks like overload.

## Before you change anything

- **Look first.** `min_rtt_calculation_active`, `rq_blocked` and `concurrency_limit` under the filter's `gradient_controller` statistics show whether refusals come during probes or after them.
- **Ask what you need it for.** In our test at 150% load, Envoy's ordinary request limits alone kept the server fully useful with almost no timeouts, but calls took about 2.5 s; with the filter about 0.1 s ([results](../repro/envoy/default-cap/RESULTS.md)).
- **You need to know the server's size.** 80% of capacity is only useful if you know the capacity. Once you do, a well-chosen fixed limit does nearly as well.
- **It does not always work.** On a second company's trace (Microsoft), two of eight functions, with rare and very long calls, still lost 1 to 2.5% ([results](../repro/envoy/second-trace/RESULTS.md)).
- **A high minimum limit has its own risk.** [envoy#50182](https://github.com/envoyproxy/envoy/issues/50182) (not ours) shows in simulation that a minimum limit above the level the limit settles at under overload can cost about 30% of throughput.
- **Check that the filter fits.** An Envoy maintainer says it is meant for requests with the same expected resource usage, and for protecting a single instance rather than several servers ([envoy#42243](https://github.com/envoyproxy/envoy/issues/42243)). The documentation's Limitations section does not mention the first point.

## The new controller without a probe

Envoy merged a second controller on December 28, 2026 ([#47989](https://github.com/envoyproxy/envoy/pull/47989), not our code). It learns from ordinary traffic, so it has no probe losses. With its default settings, in Envoy 1.41.0-dev, a backend that simply became slower had 85 to 88% of its requests refused for five minutes, and two hours at twice the capacity taught it that slow is normal. Envoy's documentation warns about the overload case. [Results](../repro/envoy/ewma-real/RESULTS.md).

## More

- [../repro/envoy](../repro/envoy): code, settings, predictions and raw results, with repeats on two other machines (x86 and ARM)
- [NOTES.md](NOTES.md): the first tests of December 2026, models and what went wrong
- Reported as [envoy#50190](https://github.com/envoyproxy/envoy/issues/50190); proposed change to the documentation's example: [envoy#50442](https://github.com/envoyproxy/envoy/pull/50442), open

Limits: one server size (64 workers), generated arrivals, response times scaled to a mean of 80 ms.
