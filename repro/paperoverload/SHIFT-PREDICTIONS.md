# Requests get heavier, the server is not overloaded: predictions
Written December 29, 2026, 12:26, before any run.

The contributor who added the tolerance to go-concurrency-limits gave this reason ([pull request 270](https://github.com/platinummonkey/go-concurrency-limits/pull/270)): at peak hours the mix of requests shifts, response times rise 1.3 to 1.5 times "without any real congestion", and the limiter cuts the limit exactly then. The tests here so far kept the service times fixed.

Simulated: 64 workers, load 50%. Then every request takes 1.4 times as long for an hour, which makes the load 70%, and then as before. Default settings, cap 200, ten seeds.

At tolerance 1 the gradient falls to 1 / 1.4, so the limit drops to its floor of 20, while 45 requests are in flight on average. The baseline needs its 600-update window to learn the new time. From E = q / (1 - g) with the gap closing as exp(-t / 300 s), the limit passes 45 after about six minutes.

- T1 (80%): fed the mean at tolerance 1, 15 to 33% of requests are rejected in the first ten minutes, at every sigma, and under 1% after that.
- T2 (90%): fed the mean at tolerance 1.5 and 2.0, under 0.5% is rejected in every period.
- T3 (75%): fed the minimum at tolerance 1, more is rejected in the first ten minutes than fed the mean, at sigma 0.5 and 1.0.
- T4 (65%): fed the minimum at tolerance 1.5 and sigma 1.0, more than 5% is rejected in the first ten minutes.
- T5 (65%): fed the minimum at tolerance 2.0 and sigma 0.5, under 1% is rejected in the first ten minutes.

Run: `go run ./repro/paperoverload -shift`.

## Outcome
All five held ([shift.txt](shift.txt)). The first published version of the program did not compile; it was fixed after the predictions, before the run. Rejected in the first ten minutes after the shift, with the server never above 70% load:

| Sigma | Fed | Tolerance 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|
| 0.25 | mean | 26.5% | 0.0% | 0.0% |
| 0.25 | minimum | 26.7% | 0.0% | 0.0% |
| 0.5 | mean | 26.5% | 0.0% | 0.0% |
| 0.5 | minimum | 38.3% | 0.0% | 0.0% |
| 1.0 | mean | 26.3% | 0.0% | 0.0% |
| 1.0 | minimum | 56.6% | 24.8% | 1.1% |

So the reason given in the pull request is right, and feeding the mean does not remove it: at tolerance 1 a change in the work itself looks like queueing until the baseline has learned it. After ten minutes the mean-fed limiter rejects nothing. The tolerance has to be larger than the shifts to be expected, and then the cap has to bound the queue in a real overload. A sudden shift is the hard case. (This page also said that a slow one is learned on the way. That had not been tested; the next section does.)

## A shift that builds up: predictions
Written December 29, 2026, 12:32, before any run. The service time rises in a straight line to 1.4 times over D seconds and stays there until the hour is over. The baseline then trails by about 0.4 T / D of the old service time, with T = 300 s, so the limit goes to about q D m / (0.4 T), m being the service time in multiples of the old one. Requests are rejected once that is below the 55 to 60 places that peaks need, which is the case for D under about 23 minutes. Fed the mean, tolerance 1, sigma 0.5:

- U1 (85%): D = 60 minutes: under 0.5% rejected in every period.
- U2 (65%): D = 30 minutes: under 2% rejected in every period.
- U3 (80%): D = 10 minutes: more than 5% rejected in the first ten or the second ten minutes.

Run: `go run ./repro/paperoverload -shift -ramp 3600` (1800, 600).

**Outcome:** all three held ([shift-ramp.txt](shift-ramp.txt)). Over 60 and over 30 minutes nothing was rejected in any period, at every sigma. Over 10 minutes, 10.3% in the first ten minutes and 6.5% in the second (10.0 to 11.2% and 6.5 to 6.8% across the three spreads).
