# How often should Envoy measure? Predictions
Written December 29, 2026, 20:05 (US Eastern), before any of these runs.

**Why.** Envoy has no default for the minRTT `interval`; it refuses the filter without one or a fixed value. Its documentation's example uses 60 seconds, and so did all our runs. Nobody we know of has measured what another value does. A longer interval should cost fewer healthy requests, because each measurement refuses some. It should also leave the filter wrong for longer after a backend becomes slower.

**What the source says** (gradient_controller.cc, v1.40.2). After a slowdown the limit settles where L = int(Lg + sqrt(Lg)), with g = 1.25 / slowdown, at least 0.5. If that is the lower limit, Envoy measures again after five updates, about half a second. If it is just above, it waits for the next scheduled measurement. With the default lower limit of 3 that gives an odd order ([calculate.py](calculate.py)): **a backend that gets 2.5 times slower should recover within seconds, one that gets 1.5 to 2 times slower should have requests refused until the next scheduled measurement**, although it has capacity to spare. The recovery after 2.5 times was shown in simulation by carrollco ([envoy#50183](https://github.com/envoyproxy/envoy/pull/50183)); we found no report of the middle case.

**What runs.** Envoy 1.40.2, 64 workers, x86 and ARM machines at GitHub, two runs each. `c`: every call takes 80 ms. `t`, `T01`, ...: recorded response times (Alibaba 2022), mean 80 ms. Defaults: probe at 3 requests, 50 samples, median. `r`: 51 for both lower limits, 500 samples, 90th percentile. Intervals 60 and 300 seconds, jitter 10%. Envoy's own request limits are raised, as in the paper.

- Slowdown: 35% load; after 700 seconds every call takes 1.5, 1.8 or 2.5 times as long. Even then at most 88% of the server is busy.
- Healthy: 70% load for 45 minutes, the first 6 left out.

| | Prediction | Confidence |
|---|---|---|
| I1 | Healthy, defaults, 300 s: snP and VMy lose 0.3 to 0.7% (at 60 s, 2.2 to 2.6% calculated) | 80% |
| I2 | Healthy, defaults, 300 s: T01 and T10 still lose at least 3% each, because a baseline learned too low now stays longer | 72% |
| I3 | 1.8 times slower, constant times: 78 to 88% refused until the next measurement, at both intervals (runs where it came within 8 s left out) | 82% |
| I4 | 1.8 times slower, 300 s: the new baseline is learned only after 195 to 310 s, every run | 82% |
| I5 | 2.5 times slower, constant times: refusals over within 15 s at both intervals, every run | 82% |
| I6 | 1.5 times slower, 300 s: 12 to 27% refused until the next measurement | 70% |
| I7 | 1.8 times slower, recorded times, 300 s: at least 50% refused until the next measurement | 65% |
| I8 | 1.8 times slower with `r` settings, 300 s: less than 15 s of traffic lost in the 300 s after the change | 72% |
| I9 | Healthy, `r` settings, 300 s: at most 0.3% refused, every run | 82% |

Seen before the runs: a 75-second trial of the workflow, without any slowdown, after the predictions were written (in it T10 lost 35% at 60 s, T01 3%, and nothing at 300 s). No prediction was changed.

A run whose load generator was ever more than 300 ms late is void and repeated once.

**What follows.** If I4 and I5 hold, a higher lower limit is worth more than its cost on healthy traffic: it also lets Envoy notice a moderate slowdown. If I8 and I9 hold too, the interval can be long once the lower limits fit the backend, and 60 seconds matters mainly with the defaults. If I4 fails, the limit does not settle where the formula says and the middle case is withdrawn.
