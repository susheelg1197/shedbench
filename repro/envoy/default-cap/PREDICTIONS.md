# Filter off, but with Envoy's own request limits

Written 2026-12-29 17:53, before any run.

**Why.** Every Envoy run in this folder raised the cluster's `circuit_breakers` to 10,000 connections, pending requests and requests. Envoy's defaults are 1,024 each. The paper compares the adaptive filter at 150% load with "filter off", where 49 to 58% of calls timed out. That is a proxy with raised limits, which the submitted text does not say. This run asks what plain Envoy does.

**Setup.** As in `gen_gwover.py`: Envoy 1.40.2, 64 workers, mean 80 ms, 70% load for 330 s, 150% for 210 s, 70% for 360 s, client timeout 10 s, the same three services. Four arms side by side: `raised` (filter off, 10,000), `default` (filter off, no `circuit_breakers` entry), `rec` (500 samples, both limits 51, median, raised) and `recdefault` (the same with Envoy's own limits). GitHub's x86 and ARM machines, two runs each: 12 values per arm. Trace: `envoy-check/envoy-remedy/trace_ordered.json` (sha256 c39cdcae).

**Reasoning.** With HTTP/1.1 upstreams, at most 1,024 requests can be on connections and 1,024 more can wait. The server finishes 800 a second, so nothing should wait longer than about 2.6 s, well under the 10 s timeout.

| | Prediction for the 150% phase | Chance |
|---|---|---|
| C1 | `raised`: at least 40% time out in all 12 | 88% |
| C2 | `default`: under 1% time out in all 12 | 80% |
| C3 | `default`: 28 to 36% refused in all 12 | 75% |
| C4 | `default`: useful work at least 95% of capacity in all 12 | 75% |
| C5 | `default`: median latency 1.0 to 3.0 s in all 12 | 75% |
| C6 | `rec`: median latency under 0.3 s in all 12 | 85% |
| C7 | `recdefault` refuses within 1 point of `rec` in each pair, at both loads | 80% |

**What follows.** If C2 and C4 hold, Envoy's own limits already prevent the timeouts and the lost work, and the filter's gain under overload is lower latency, not more work. The paper's revision, the study sheet and the pages here will say so.
