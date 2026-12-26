# Predictions for vllm-project/router#810, section 4

Written: Sat Dec 26 02:40:50 EST 2026 (from `date`). The issue, linked issues and prior-art code had been read. No simulation or search code existed yet.

## Notation
One limit `K`. `N = L + F`: local in flight plus everything else on the worker (other routers, direct traffic).
A scrape starts at `t0`, the gauge is read at `t1`, the value arrives at `t2`. `E = N(t1)`.
`A`, `C`: local dispatches and completions since the sample. `P = 0` below because it is added to every rule alike.

## Hand analysis (error = estimate - truth)
Instantaneous sample (`t0 = t1 = t2`, baseline `L0 = L(t1)`):

| rule | estimate | error |
|---|---|---|
| RFC | max(L, E + max(0, L-L0)) | `F(t1)-F` + `max(0, L0-L)` |
| net (no inner clip) | max(L, E + L - L0) | `F(t1)-F` |
| separate counters | E + A - C | the same as net, because `L - L0 = A - C` |
| live dispatches since sample | E + (dispatches since the sample still in flight) | `F(t1)-F` + older local requests finished since |
| local only | L | `-F` |

- One router, no other traffic: net is exact. The RFC equals `max(L, L0)`: exact while L has not fallen below L0, too high after it has.
- The RFC estimate is never below `E`. So a sample with `E >= K` closes the scope until the next sample or expiry, whatever the router completes itself.
- "Departures can hide arrivals" is not an error for local requests when the baseline matches the sample: a departure and an arrival really do cancel in a count. It is an error only for foreign traffic or for a mismatched baseline.
- Too low: foreign arrivals since the sample; local dispatches after `t1` but before a baseline taken at `t2`; local completions before `t1` but after a baseline taken at `t0` (net only).
- Several routers on one sample with `K-E` free: each may add `K-E`, so the overshoot can reach `(R-1)(K-E)` for the RFC and for net alike.
- Delay: `L(t1)` lies between the minimum and maximum of `L` over `[t0,t2]`, so `E + L - min` is a safe upper estimate apart from foreign change. Simpler and looser: dispatches since `t0` minus completions since `t2`.
- Long and short requests mixed: the RFC excess is the count of net local drain, so short requests against a long poll interval are its worst case.
- Lost or late sample: the RFC hold lasts longer; foreign error grows with age for all rules.

## Predictions
1. One router, load >= 95%: the RFC leaves clearly more free slots unused while requests wait than net, growing with (poll interval / request time).
2. At 70% load the rules are nearly the same.
3. Two and four routers: net has more refusals than the RFC, since the clip acts as slack that hides foreign arrivals.
4. After a full sample the RFC reopens after about the remaining poll interval; net reopens on the first local completion.
5. The RFC's own hold (one probe per recheck, plus a refresh) closes much of the gap but not all for short requests.
6. Net has a fairness cost: a router with nothing in flight gets no slot while other routers refill their own.

## Kill rules
- K1. If net does not cut unused free slots by at least 2 points of capacity in at least half of the one-router cells at 95% and 120% load, propose no change.
- K2. If the RFC with its hold and refresh is within 1 point of net on unused slots, say the formula is good enough as proposed.
- K3. If net raises refusals by more than 1 point in most multi-router cells, do not recommend it without that condition in the first lines.
- K4. If the exhaustive search breaks an identity or bound, drop that statement.

## Change made after a first look (recorded Sat Dec 26 02:48:24 EST 2026)
A 3-seed quick run showed that a refused request freed its own ledger slot and released the next waiter into the same full worker, for every rule. That is a flaw of the model, and the RFC asks for a short hold after a refusal. A 250 ms pause (ended by a new sample) now applies to every rule. The version without it is kept as a variant. A rule `netmin` (baseline = lowest ledger value during the scrape) was added at the same time. Predictions and kill rules are unchanged.
