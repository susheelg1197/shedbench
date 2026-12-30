# How often should Envoy measure? Results
Run 52651997356, December 29, 2026. Forecasts I1 to I9 were pushed before the run ([PREDICTIONS.md](PREDICTIONS.md)). Envoy 1.40.2, 64 workers, mean response time 80 ms, two runs each on x86 and Arm machines at GitHub. Envoy's own request limits are raised.

**In short.** With Envoy's default probe settings a moderate slowdown is worse than a large one when response times are even. At an interval of 300 seconds, a server that became 1.8 times slower had 83% of its requests refused for about four minutes; one that became 2.5 times slower was over it in 6 seconds. With recorded, uneven response times the 1.8 case took 6 to 11 seconds. In normal traffic the longer interval costs less: 0.41 to 0.52% of requests refused instead of 2.18 to 2.65% on two services. On two whose baseline is learned too low the loss is smaller on average but varies a lot (0.48 to 11.48%, against 6.08 to 13.64%). With both lower limits at 51, 500 samples and the 90th percentile, nothing exceeded 0.10%, and after a slowdown at most 0.1 s of traffic was lost when calls became 1.8 times slower.

## After a slowdown, 35% load
| Calls take | Response times | Settings | Interval | Runs | Refusals over after | Seconds of traffic lost in 300 s |
|---|---|---|---|---|---|---|
| 1.5 times as long | all equal | defaults | 60 s | 4 | 12 to 21 s | 13 to 17 |
| 1.5 times as long | all equal | defaults | 300 s | 4 | 235 to 265 s | 97 to 110 |
| 1.8 times as long | all equal | defaults | 60 s | 4 | 6 to 13 s | 14 to 20 |
| 1.8 times as long | all equal | defaults | 300 s | 4 | 236 to 284 s | 196 to 235 |
| 1.8 times as long | recorded | defaults | 60 s | 4 | 6 to 8 s | 15 to 17 |
| 1.8 times as long | recorded | defaults | 300 s | 4 | 6 to 11 s | 5 to 8 |
| 2.5 times as long | all equal | defaults | 60 s | 4 | 6 to 7 s | 19 to 20 |
| 2.5 times as long | all equal | defaults | 300 s | 4 | 6 s | 5 |
| 2.5 times as long | recorded | defaults | 300 s | 4 | 6 to 7 s | 5 to 6 |
| 1.8 times as long | all equal | both lower limits 51, 500 samples, p90 | 300 s | 4 | 0 s | 0 |
| 1.8 times as long | recorded | both lower limits 51, 500 samples, p90 | 300 s | 4 | 0 s | 0 |
| 2.5 times as long | all equal | both lower limits 51, 500 samples, p90 | 300 s | 4 | 3 s | 1 |

The lost seconds include the refusals of ordinary measurements, which weigh more at 60 s.

Why: the limit settles near g/(1-g)², with g = 1.25 divided by the slowdown. Envoy measures early only when the limit stays at its minimum, 3 by default. At 2.5 times it falls to 3. At 1.8 times it rests at 7, at 1.5 times at 21 (recorded in every run), so the next scheduled measurement has to end it. The recovery after 2.5 times was shown first in simulation by carrollco ([envoy#50183](https://github.com/envoyproxy/envoy/pull/50183)).

## Healthy, 70% load
| Service | Settings | 60 s: refused in each run | 300 s: refused in each run |
|---|---|---|---|
| T01 | defaults | 6.08%, 12.94%, 6.63%, 6.34% | 0.48%, 2.18%, 3.63%, 0.98% |
| T10 | defaults | 11.37%, 13.64%, 12.20%, 13.55% | 1.21%, 11.48%, 6.94%, 1.77% |
| VMy | defaults | 2.30%, 2.27%, 2.22%, 2.18% | 0.41%, 0.44%, 0.43%, 0.45% |
| snP | defaults | 2.61%, 2.62%, 2.65%, 2.55% | 0.50%, 0.52%, 0.50%, 0.43% |
| T01 | both lower limits 51, 500 samples, p90 | 0.10%, 0.10%, 0.09%, 0.10% | 0.02%, 0.02%, 0.02%, 0.02% |
| VMy | both lower limits 51, 500 samples, p90 | 0.08%, 0.09%, 0.09%, 0.08% | 0.02%, 0.02%, 0.02%, 0.02% |

The first version of [judge.py](judge.py) also counted the 330 seconds of warm-up, which the plan leaves out. I2 then looked held. The corrected version counts only the 40 minutes.

Envoy's own controller source in simulated time ([source-sim](source-sim/)) gives the same picture: at 60 s, 2.2% for VMy, 2.6% for snP, 5 to 10% for T01 and 12 to 19% for T10, over 8 start positions. One T01 run here lost more, 12.9%, and one T10 run slightly less, 11.4%.

## Forecasts
| | Outcome |
|---|---|
| I1 | held: 0.41 to 0.52% refused at 300 s, 2.18 to 2.65% at 60 s |
| I2 | **missed**: on average T01 lost 1.8% and T10 5.4% at 300 s (at 60 s 8.0% and 12.7%) |
| I3 | held: 83% refused until the next measurement |
| I4 | held: new baseline learned after 236 to 283 s |
| I5 | held: over after 6 to 7 s |
| I6 | **missed**: 41%, not 12 to 27%. Envoy's histogram keeps two significant digits and reads 120.7 ms as 124.8 ms, so it sees 1.55 times slower |
| I7 | held; loosely worded: the refusals were heavy, but the next measurement came within 3 to 8 seconds, so this does not support a long outage with uneven response times |
| I8 | held: at most 0.1 s of traffic lost |
| I9 | held: at most 0.02% |

## Limits
One server size, one load for each part, two intervals, jitter 10%. Neither interval was shown to be the best. In simulated time, some other start positions in the same recorded response times lost much more than these runs did (at 1.5 times slower, 23 of 40 lost more than 60 of 300 seconds, the worst 169), so the short recoveries above hold for 1.8 and 2.5 times only. To judge again from the raw data in [raw](raw): `./unpack.sh OUT && python3 judge.py OUT`.
