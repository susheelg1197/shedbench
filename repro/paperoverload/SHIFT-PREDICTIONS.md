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
