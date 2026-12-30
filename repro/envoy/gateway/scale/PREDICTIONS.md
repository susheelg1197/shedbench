# What does one filter per route cost? (written Dec 30, 00:30, before any run)
Envoy 1.40.2 and the dev image, 2 workers, one listener with N disabled adaptive_concurrency filters (update every 100 ms), one route that enables the first. N = 0, 1, 100, 500, 2000. Three rounds in turn.
- Idle CPU at N = 2000: 1 to 8% of a core; at 100 under 0.5%.
- Memory at 2000: 5 to 60 MB more than at 0.
- Envoy CPU per request (2,000 requests/s, 2 connections so that nothing is refused, 15 s): at 100 less than 10 microseconds more than at 1; at 2000 between 20 and 300 microseconds more.

## Second version (written Dec 30, 00:41, after the first run and before this one)
The first run showed no idle CPU at all (0.15 to 0.2% at every N): those filters had never served a request, and Envoy does not re-arm the update timer inside an unfinished measurement. Now every route gets 60 requests first. Four rounds.
- Idle CPU at 2000: 2 to 15% of a core; at 100: under 1%.
- CPU per request at 2000: 10 to 120 microseconds more than at 1.

## Outcome (Dec 30, 01:01; run 52688708629)
Idle CPU at 100: held (0.41, 0.39%). At 2,000: 1.86 and 1.17%, below the forecast 2 to 15%: missed. CPU per request at 2,000 against 1: +8 and +23 microseconds with noise of up to 70: not resolved.
