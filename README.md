# shedbench

Can your load shedder refuse traffic your service has room for? Some do.

shedbench runs Go concurrency limiters and load shedders behind their own HTTP middleware, with default
settings, in front of a real HTTP server. It measures how many requests are answered in time during spikes,
slowdowns and retry storms, and how long recovery takes.

**Main result.** In `go-concurrency-limits` v1.0.2, the default limiter gives the Gradient2 algorithm the
*minimum* latency of each window. The algorithm was written for the *average*. With widely spread response
times, the limit stays low and a healthy service turns requests away: at 70% load, the reproducer still
refused about 100 of 560 requests per second after 30 seconds (lognormal latency, sigma 0.5).

**Status, December 2026**
- Reported upstream. v1.0.3 adds an opt-in constructor that uses the average
  ([#274](https://github.com/platinummonkey/go-concurrency-limits/pull/274)). The old default is unchanged.
- The paper is under review. A [preprint](paper/paper.pdf) and the scripts for its numbers are here.
- [envoy-check](envoy-check): Envoy's adaptive concurrency filter refused at least 2% of healthy requests on all 19
  services tested with its defaults. The page shows the settings that brought that to at most 0.17%, and their limits.
- [vllm-kv-admission](vllm-kv-admission) is a separate study: how much memory an LLM server (vLLM) should hold
  back when it starts requests, on a CPU and on a GPU, with predictions published before the runs.

**Read this first.** Most runs used one laptop and a synthetic service. This is not a ranking. Several
effects are documented by the libraries or go away with configuration; the sections below say which.

**Try the main result in one command:** `go run ./repro/gradient2`

Corrections are welcome: open an issue with your command and output.

## What is tested

| Name | What it is | What it is told |
|---|---|---|
| `none` | No protection | nothing |
| `static` | Fixed concurrency cap, 4 × workers | worker count |
| `ratelimit` | `golang.org/x/time/rate` token bucket at healthy capacity | healthy capacity |
| `aimd-ref` | Textbook additive-increase, multiplicative-decrease limiter written for this suite | the latency objective |
| `gcl-vegas` | `platinummonkey/go-concurrency-limits` v1.0.2, default Vegas limit, its `NewServerMiddleware` | nothing |
| `gcl-gradient2` | Same library, default Gradient2 limit | nothing |
| `gcl-aimd` | Same library, default AIMD limit | nothing |
| `failsafe` | `failsafe-go` v0.9.8 adaptive limiter with defaults, its `failsafehttp.NewHandler` | nothing |
| `codel` | `bohde/codel` v0.2.0, README settings, outstanding cap set to the worker count | worker count |
| `gcl-aimd-fastwin` | Ablation only, not a default: `gcl-aimd` with a 100 ms window instead of 1 s | nothing |

The libraries see only what their own middleware sees: response status codes and timings. The harness never
feeds them a signal.

## How it works

One Go binary. `shedbench run` starts `shedbench serve` as a child process and sends load to it over loopback
HTTP/2.

- **Service:** a pool of workers. Service time has a set mean and one of three distributions: exponential
  (default), lognormal (sigma 0.5), or uniform within 10% of the mean. A scenario can slow the service down.
- **Two service modes.** Without `-enforce-deadline` the service finishes every request however late. With it,
  the service gives each request the deadline as a time budget, cancels overdue work and answers 504.
- **Load:** open loop, Poisson arrivals on a fixed schedule. Latency is counted from the scheduled arrival, so a
  slow server cannot hide its own delay. Each attempt has a client deadline. Retries use seeded jitter.
- **Measures:** share answered in time (mean and 95% interval over repeats), rejected, late, p99 of answered
  requests, seconds to recover, attempts per request, the limit each strategy chose every 100 ms, and harness
  health (errors, worst scheduling lag, measured service time).

Scenarios are in [scenarios.json](scenarios.json): `spike`, `brownout`, `ramp`, `retrystorm`, `brownout-long`,
`steady`.

## Reproduce

```bash
go build -o shedbench .
python3 matrix.py --repeats 10 --parallel 4 --extra=-enforce-deadline --out results/deadline
python3 analyze.py results/deadline
python3 limits.py results/deadline brownout gcl-aimd,gcl-aimd-fastwin,aimd-ref
```

Larger service: add `--scenarios steady --extra="-workers 64 -service 80ms -deadline 800ms -dist lognormal"`.

## Results so far

Machine: one laptop, server and load generator on the same host. 982 runs, zero harness errors.
Full tables and charts are in each `results/<name>/summary.md`.

### 1. Gradient2 receives the window minimum, though it is written for the average

This is the one finding worth reporting upstream. It is reproduced without this harness in
[repro/gradient2](repro/gradient2/main.go) and [repro/sweep](repro/sweep/main.go).

In `go-concurrency-limits` v1.0.2, `limiter.DefaultLimiter` passes each window's **minimum** latency to
whatever limit it wraps (`limiter/default.go`, `CandidateRTTNanoseconds`). The doc comment on
`Gradient2Limit` says the algorithm uses the **average**, because the minimum causes "excessive load
shedding" (`limit/gradient2.go`). `limit.WindowedLimit` does pass the average.

Effect on a service that is never overloaded, limit after 120 one-second windows, starting at 20
(mean of 20 seeds, algorithm only, no clocks):

| Latency spread (mean 80 ms) | Fed the minimum | Fed the average |
|---|---|---|
| Uniform within 10% | 115 | 113 |
| Lognormal, sigma 0.25 | 76 | 106 |
| Lognormal, sigma 0.5 | 53 | 97 |
| Lognormal, sigma 1.0 | 21 | 78 |
| Exponential | 20 | 86 |
| 5 ms floor plus exponential | 92 | 87 |

With widely spread latencies and no hard floor, the limit stays at its minimum of 20 and the limiter
rejects traffic a healthy service could serve. With a hard latency floor, or little spread, there is no
effect. End to end, with the real `DefaultLimiter` at its defaults and 64 workers at 70% load, the
reproducer still rejects 98 of 560 requests per second after 30 s (lognormal, sigma 0.5).

The library's maintainer merged an opt-in fix ([#274](https://github.com/platinummonkey/go-concurrency-limits/pull/274)). The Java
original does not pass the minimum: its limiters pass every single latency to the limit
([AbstractLimiter](https://github.com/Netflix/concurrency-limits/blob/78a74b9878d38c4c048b0304ce12a162ab7b7222/concurrency-limits-core/src/main/java/com/netflix/concurrency/limits/limiter/AbstractLimiter.java)), and its
[WindowedLimit](https://github.com/Netflix/concurrency-limits/blob/78a74b9878d38c4c048b0304ce12a162ab7b7222/concurrency-limits-core/src/main/java/com/netflix/concurrency/limits/limit/WindowedLimit.java) passes the window's average by default.
That does not make it safe in every setup. In [our simulation](repro/java-overload) with the library's own classes and no
`WindowedLimit`, Gradient2 still refused 21% (sigma 0.5) and 54% (sigma 1) of requests at 70% load. Inside `WindowedLimit` it
refused less than 0.1%.

### 1b. Context from the larger-service runs (not defects)

64 workers, 80 ms mean, steady 70% load for 60 s. Share answered in time over the whole minute, 4 runs
each. These numbers include the start-up ramp, so they depend on run length.

| Strategy | Exponential | Lognormal | Near-constant |
|---|---|---|---|
| `aimd-ref`, `codel` | 100% | 100% | 100% |
| `gcl-aimd` | 73.5% | 73.6% | 73.6% |
| `failsafe` | 69.8% | 74.3% | 85.6% |
| `gcl-gradient2` | 47.8% | 71.1% | 81.1% |
| `gcl-vegas` | 20.0% | 26.9% | 82.0% |

How to read this, after review against the library sources:

- **Slow start is by design.** Initial limits are 10 to 20 and move one step per window. Each library lets
  the user set the initial limit. `aimd-ref` and `codel` score 100% only because they are told the worker
  count, so they are not a fair comparison here.
- **The Vegas result is already documented** by the library (minimum latency causes bias and drift). The
  exponential column overstates it, because exponential sleeps have no latency floor.
- **The failsafe rejections are documented** too: its docs say the limiter without queueing may reject
  unexpectedly and point to `WithQueueing`.
- **The window settings** (1 s, 100 samples) match the library's internal defaults, which its HTTP
  middleware applies only to Vegas. For AIMD and Gradient2 they are this suite's choice of the same values.

### 2. Slow recovery of `gcl-aimd` after a slowdown

8 workers, 10 ms service, deadline enforced, service 3× slower for 10 s
([table](results/deadline/summary.md), [limit traces](results/deadline/limits_brownout.svg)):

| Strategy | Answered in time | Recovery |
|---|---|---|
| most others | 81 to 82% | 0 s |
| `gcl-aimd` | 64.6% ± 3.2 | 10 s (max 13) |
| `gcl-aimd-fastwin` (ablation) | 76.4% ± 1.2 | 1 s |

The limit moves once per 1 s sampling window, down 10% on any window with a failure, up by one otherwise.
The fast-window ablation recovers ten times faster, which points to the window, though it changes the
window length and the minimum sample count together. Below a limit of 10 each decrease is one step, and
rejected requests do not count toward the 100 samples, so windows stretch beyond 1 s. A maintainer would
likely call this AIMD working as designed: in this scenario no limiter at all does as well. With lognormal
service times the gap shrinks to 78.9% against about 82% ([table](results/deadline-lognormal/summary.md)), so
the size of the effect depends on the workload. Without an enforced deadline the limiter never sees a
failure and the effect does not appear.

### 3. Other observations

- Without an enforced deadline, `none` and `ratelimit` collapse (10 to 25% in time) and `none` never recovers
  from a retry storm. Every concurrency limiter prevents this.
- `spike`, `ramp` and `retrystorm` do not separate the concurrency limiters at the small operating point.
- At 64 workers with a slowdown, see [large-deadline](results/large-deadline/summary.md) and
  [large-nodeadline](results/large-nodeadline/summary.md). Those runs are dominated by the start-up ramp in 1b.

## Limits of these numbers

- **One machine, loopback.** No network, no garbage-collection pressure from real work, no multi-instance
  effects. A few runs hit a host pause of about 110 ms (worst scheduling lag is listed in each summary).
- **Synthetic service.** Sleep-based workers. With exponential times and an enforced deadline, cancelling
  long jobs makes `none` look good (82%); with lognormal times it drops to 72%. Rankings that depend on the
  distribution are reported per distribution.
- **Defaults only.** Every library can be configured out of 1b and 2 (initial limit, window, minimum limit).
- **No tuned baseline.** The Java original is compared only in a [separate simulation](repro/java-overload), not in these runs.
- **Capacity reference is an estimate**, not a strict limit.
- **Small samples at the larger service** (4 to 6 runs, wide intervals for `failsafe` and `gcl-gradient2`).
- **Statistics are unpaired** and not corrected for multiple comparisons.
- **Not yet done:** a reproducer without this harness for sections 1b and 2 (section 1 has [one](repro/gradient2/main.go)), and
  these 982 runs on a second machine.

Related work and positioning: [RELATED_WORK.md](RELATED_WORK.md). Old in-process model results are kept in
`results/v0-model` for reference only.

## Paper

A preprint describing the main result is in [paper/paper.pdf](paper/paper.pdf) (journal layout: [paper/paper_elsevier.pdf](paper/paper_elsevier.pdf)). The scripts under `repro/` regenerate every number in it.

Checked on December 28, 2026 from a fresh copy on Linux, x86 and ARM: `repro/paper`, `repro/papersim`, `repro/papertrace`
(from the raw public trace), `repro/papertrace-notimeout`, `repro/paperoverload`, `repro/java-overload` and `backend-signal` print exactly the saved output. The real-server test in `repro/paperserver` needs `setup.sh` first; it was run for
90 seconds there, not for the full 40 minutes.

Two tests made after the preprint, not in it:

- [A second company's trace](repro/papertrace/azure/RESULTS.md): the spread of the window minimum sorted 9 of 10 functions correctly on data it had not seen, but dropping the fastest 0.1% of readings, which ended every rejection on the first trace, did not help the two worst functions here.
- [Two of the 19 trace services contain 111 calls that look like timeouts](repro/papertrace-notimeout). They cause both
  cases in which the average also fails. Without them the average rejects nothing at 70% load.
- A real overload, [simulated for an hour](repro/paperoverload) and [run on a real server for twenty
  minutes](repro/paperoverload-server), with matching results. At tolerance 1 the average keeps the server busy, but its limit drifts up: the median response time doubles within an hour of overload and keeps growing. At
  1.5 it drifts much faster and only the cap on the limit stops it, as already reported for the Java original.
