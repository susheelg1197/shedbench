# Does the mean still protect the server when the overload is real?
Written 2026-12-28 10:31, before any of these runs. Paper 1 shows that a mean-fed Gradient2 avoids false rejections and leaves this question open.

Same simulator and library code as ../papersim (go-concurrency-limits v1.0.2, 64 workers, first come first served, mean service time 80 ms, one-second windows). 30 minutes at 70% load, then 60 minutes at 150%, then 30 minutes at 70%. Lognormal service times, sigma 0.25, 0.5 and 1.0. Fed the minimum or the mean, tolerance 1 and 1.5, library cap 200 and a cap of 1000. 10 seeds. A second case keeps the arrivals at 70% and halves the workers for the 60 minutes.

Reported for the first 30 s of the overload, 30 s to 2 min, 2 to 10 min and 10 to 60 min: median response time of admitted requests, useful work (busy workers), limit.

- O1 (80%): from 30 s on, useful work with the mean is at least as high as with the minimum in every case at tolerance 1, within 1 point.
- O2 (85%): from 30 s on, the median response time is higher with the mean than with the minimum in every case at sigma 0.5 and 1.0, tolerance 1.
- O3 (60%): with the mean, tolerance 1 and sigma 0.5, the median stays below twice the unloaded median (71 ms) from 2 to 10 minutes.
- O4 (65%): over the hour the mean-fed limit climbs, because the long average learns the queue: its mean limit from 10 to 60 min is higher than from 2 to 10 min in every case.
- O5 (55%): at tolerance 1.5 with a cap of 1000, the mean-fed limiter lets the median grow above 5 times the unloaded one within the hour.
- O6 (70%): after the overload the mean-fed limiter rejects less than 1% from 2 to 30 min at every sigma, tolerance 1.

Consequence: whatever comes out goes into Paper 1's first revision, also if the mean protects worse.
