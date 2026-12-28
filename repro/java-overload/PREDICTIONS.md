# Netflix's own Gradient2 under a real overload
Written 2026-12-28 10:50, before any run of src/Overload.java. The drift itself is known: Netflix/concurrency-limits issues 244 and 137. The Go port has been measured (../paperoverload). Known from December 15: behind its one-second window the Java class reached its cap of 200 under overload.

- J1 (80%): behind the one-second window with the default cap, the mean limit from 10 to 60 minutes is above 190 at every spread, and the median response is above 2.5 times the unloaded one.
- J2 (75%): with a cap of 1000 that median is above one second at every spread.
- J3 (85%): with a cap of 80 that median stays below 1.7 times the unloaded one, with at least 99% useful work and nothing rejected before the overload (below 0.5%).
- J4 (60%): without a window the default cap is reached sooner: its mean limit from 30 s to 2 min is higher than with the window at sigma 0.25.
- J5 (60%): without a window at sigma 1.0 the limiter rejects more than 10% before the overload.
