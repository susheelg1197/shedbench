# Results: Envoy's own request limits do most of the protecting

12 runs (3 services, x86 and ARM, two each), Envoy 1.40.2, December 29, 2026. All seven [predictions](PREDICTIONS.md) held in every run.

**In short.** With the filter off and Envoy's default limits (1,024 connections, pending requests and requests), a server at 150% load kept doing 98 to 100% of its possible work, and at most 0.24% of calls timed out. The 49 to 58% timeouts that our pages and the submitted paper report for "filter off" came from raising those limits to 10,000. What the adaptive filter gains is waiting time: a median of 0.05 to 0.10 s instead of 2.5 to 2.6 s, for 2 to 4% less work in each pair of runs.

With its default probe settings the filter did 62 to 94% of the possible work in the paper's runs, less than plain Envoy here.

12 files, 12 runs, largest lag 34.0 ms

| Arm at 150% | refused % | timed out % | useful work % | median ms | 99th percentile ms |
|---|---|---|---|---|---|
| raised | 12.67 to 15.34 | 49.69 to 57.18 | 42.1 to 54.7 | 9411 to 9805 | 9995 to 9998 |
| default | 33.49 to 34.17 | 0 to 0.24 | 98.4 to 99.7 | 2484 to 2628 | 2789 to 3089 |
| rec | 35.35 to 36.66 | 0 to 0 | 95 to 97 | 45 to 97 | 215 to 478 |
| recdefault | 35.26 to 36.87 | 0 to 0 | 94.7 to 97.1 | 45 to 100 | 216 to 477 |

refused at 70%, both phases: {'raised': (0.0, 0.0), 'default': (0.0, 0.0), 'rec': (0.03, 0.14), 'recdefault': (0.04, 0.13)}
C1 HELD 12 of 12
C2 HELD 12 of 12
C3 HELD 12 of 12
C4 HELD 12 of 12
C5 HELD 12 of 12
C6 HELD 12 of 12
C7 HELD 36 of 36

`raised`: filter off, limits 10,000. `default`: filter off, Envoy's limits. `rec`: 500 samples, both limits 51, limits 10,000. `recdefault`: the same with Envoy's limits.

**What this does not show.** One mean response time (80 ms), 64 workers and a client timeout of 10 s. The queue that the default allows is about 2,000 requests, so a server that finishes far fewer a second would still see timeouts: at 100 a second, 2,000 waiting requests are 20 s of work.
