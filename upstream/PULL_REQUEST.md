# Pull request for platinummonkey/go-concurrency-limits

Opened Dec 12, 2026: https://github.com/platinummonkey/go-concurrency-limits/pull/274 (merged, released in v1.0.3). Patch: [default-limiter-average-rtt.patch](default-limiter-average-rtt.patch), against `master` at
`8ed1638` (v1.0.2 + 6). `go test ./...` passes.

**Title:** limiter: add NewDefaultLimiterWithAverageRTT so Gradient2Limit can receive the window average

---

## What

Adds `limiter.NewDefaultLimiterWithAverageRTT`, a `DefaultLimiter` that reports each sample window's average
RTT to the `Limit` instead of its minimum. `NewDefaultLimiter` is unchanged. Also adds a note to the
`Gradient2Limit` doc comment pointing at it.

This is the option discussed in #60 ("make a PR with a custom implementation or flag to set the options on
the `Default` type of limiter").

## Why

`DefaultLimiter` passes `CandidateRTTNanoseconds()` (the window minimum) to every limit. The `Gradient2Limit`
doc comment says the algorithm uses the average, because the minimum "can result in an bias towards an
impractically low base RTT resulting in excessive load shedding". `limit.WindowedLimit` passes the average,
as does the Java library's `WindowedLimit` by default (`AverageSampleWindowFactory`).

With the minimum, `shortRTT` is the fastest request of the window, which is noisy when latencies vary and
have no hard floor. `longRTT / shortRTT` is then below 1 in many windows on a service that is not overloaded,
and the limit grows slowly or stays at `minLimit`.

Limit after 120 windows of 300 samples, `NewDefaultGradient2Limit`, in-flight equal to the limit, no drops,
mean of 20 seeds:

| Latency (mean 80 ms) | Fed the window minimum | Fed the window average |
|---|---|---|
| Uniform within 10% | 115 | 113 |
| Lognormal, sigma 0.25 | 76 | 106 |
| Lognormal, sigma 0.5 | 53 | 97 |
| Lognormal, sigma 1.0 | 21 | 78 |
| Exponential | 20 | 86 |
| 5 ms floor plus exponential | 92 | 87 |

End to end with `NewDefaultLimiter(gradient2, 1e9, 1e9, 1e5, 100, ...)`, 64 workers, 80 ms mean lognormal
latency (sigma 0.5), 560 requests/s offered (70% of capacity): the limit is 40 after 30 s and 98 requests/s
are still rejected.

<details><summary>Reproducer (algorithm only, no clocks)</summary>

```go
package main

import (
	"fmt"
	"math"
	"math/rand/v2"

	"github.com/platinummonkey/go-concurrency-limits/core"
	"github.com/platinummonkey/go-concurrency-limits/limit"
)

func main() {
	r := rand.New(rand.NewPCG(1, 2))
	newG2 := func() *limit.Gradient2Limit {
		return limit.NewDefaultGradient2Limit("g2", limit.NoopLimitLogger{}, core.EmptyMetricRegistryInstance)
	}
	byMin, byAvg := newG2(), newG2()
	for w := 1; w <= 120; w++ {
		lo, sum := int64(math.MaxInt64), int64(0)
		for i := 0; i < 300; i++ {
			d := int64(80e6 * math.Exp(r.NormFloat64()-0.5)) // lognormal, sigma 1.0, mean 80 ms
			lo, sum = min(lo, d), sum+d
		}
		byMin.OnSample(0, lo, byMin.EstimatedLimit(), false)
		byAvg.OnSample(0, sum/300, byAvg.EstimatedLimit(), false)
	}
	fmt.Println("fed minimum:", byMin.EstimatedLimit(), " fed average:", byAvg.EstimatedLimit())
}
```

</details>

## Compatibility

No behaviour change for existing callers. The new constructor takes the same arguments as
`NewDefaultLimiter`.

## Tests

`TestDefaultLimiterReportedRTT` checks that `NewDefaultLimiter` reports the window minimum and the new
constructor reports the window average. `go test ./...` passes.

## Questions

- Would you prefer an option on the existing constructors over a new constructor?
- `NewDefaultGradient2Limit` uses an RTT tolerance of 1.0 while the Java default is 1.5. Happy to leave that
  alone, just noting it since #270 added the knob.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
