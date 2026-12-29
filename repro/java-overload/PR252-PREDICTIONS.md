# Netflix/concurrency-limits #252 on real response times: predictions
Written December 29, 2026, 13:29, before the run.

[#251](https://github.com/Netflix/concurrency-limits/issues/251) explains why Gradient2Limit keeps its limit low when it is given single response times that vary: fast samples cut the long average too often. [#252](https://github.com/Netflix/concurrency-limits/pull/252) cuts only after ten fast samples in a row. Its tests use synthetic response times.

Test: Trace.java (45 requests in flight on average, no overload, library defaults, five seeds of one hour) with the class of #252 at 50b8efa, on the 19 Alibaba interfaces and the ten Azure functions of ../papertrace. Main at 78a74b9 rejects more than 1% on 4 of the 19 without a window; for the ten Azure functions the same count is taken in this run.

- P1 (85%): with #252 fewer interfaces and functions of the 29 lose more than 1% than on main.
- P2 (60%): with #252 at most 2 of the 19 do.
- P3 (55%): at least one of the 29 still loses more than 10%.
- P4 (90%): none loses more than on main by over 1 point.

Status on December 29: not run yet.
