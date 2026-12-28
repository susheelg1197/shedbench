# The overload on a real server: predictions
Written 2026-12-28 10:37, after a one-minute trial of the program and before any full run.

A Go net/http server with 64 workers behind the library's own middleware and DefaultLimiter, and a separate client process: 5 minutes at 70% load, 20 minutes at 150%, 5 minutes at 70%. Lognormal service times, sigma 0.5 and 1.0. Four limiters: minimum at tolerance 1; mean at tolerance 1; mean at 1.5 with a cap of 200; mean at 1.5 with a cap of 1000. Two seeds, eight runs side by side on one laptop. The simulator ran the same schedule first: simulated.txt.

- R1 (75%): for the mean-fed limiters, the share of rejected requests is within 2 points of the simulated one from 30 s on, in every phase and run.
- R2 (75%): the mean-fed limiters keep at least 99% of the workers busy from 30 s to 20 min, in every run.
- R3 (70%): their median response time from 10 to 20 min is within 15% of the simulated one, in every run.
- R4 (85%): at sigma 1.0 the minimum-fed limiter keeps less than 40% of the workers busy during the whole overload.
- R5 (80%): at tolerance 1.5 with a cap of 1000 the median from 10 to 20 min is above three times the unloaded one (71 and 49 ms).

A run counts only if the client never fell more than 200 ms behind its schedule and saw no errors. A discarded run is repeated once and named.
