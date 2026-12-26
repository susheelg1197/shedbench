# Results: occupancy estimate in vllm-project/router#810, section 4

**Verdict: worth saying. The inner `max(0, L - L0)` should go.** `max(L, E + L - L_min)`, with `L_min` the lowest local count during the scrape, left fewer slots unused in every cell at 95% and 120% load, and raised refusals by at most 0.5 points. The gain is large with one router and short requests, small with four routers and 4 s requests. The RFC's own probe and refresh remove most of the gap if they run about every 100 ms.

Status: simulation only. No real vLLM was run.

Run: `python3 run.py` (Python 3.9+, no packages, about 8 minutes on 8 cores; `--quick` about 1 minute). Two full runs gave identical results.json.

## What is exact
`N = L + F` is truth, `F` is everything not sent by this router, `t1` is when the gauge was read, `P = 0`.

| rule | error with an instant sample |
|---|---|
| RFC | `F(t1) - F` + `max(0, L0 - L)` |
| net: `max(L, E + L - L0)` | `F(t1) - F` |
| separate counters: E + sent - finished | identical to net, since `L - L0 = sent - finished` |
| live: E + sent since the sample and still in flight | `F(t1) - F` + older local requests finished since |

- Always net <= RFC <= live. With one router and no other traffic net is exact, and the RFC equals `max(L, L0)`.
- The RFC estimate never falls below `E`, so `E >= K` closes the scope until the next sample or expiry.
- "Departures hide arrivals" is not an error for local requests if the baseline matches the sample. The two cancel in a count. It is an error only for other traffic.
- Scrape delay (ledger and gauge moving together): `E + L - L_min` is off by the change in F since `t1`, plus between 0 and `L_max - L_min` over the scrape window. Both ends are reached, so without knowing `t1` no smaller safe baseline exists.
- Looser form: sent since scrape start minus finished since receipt. Excess is at most the number of local events inside the window.
- If dispatch-to-gauge or finish-to-ledger lag can reach `g`, the window must be widened by `g` on both sides. Without this, undercounts occur (found by the search). This was checked for the counter form. For `L_min` the lag is only simulated.
- Several routers on one sample with no newer one and no direct traffic: overshoot can reach `(R-1)(K-E)`, for the RFC and net alike. Counting own growth R times (`share`) limits it to `R-1`.
- A cancelled request may still hold an engine slot. Keep it charged until a sample that starts later.

All were checked by exhaustive search: traces up to 6 events, scrape start, read and receipt in every position, 3 or fewer routers with limit 4 or less. The search supports the short algebra; it is not a proof for all sizes.

## Simulation
One worker, limit 64, Poisson arrivals, 5 s maximum wait, 300 s runs with the first 30 s discarded, 20 seeds. Scrapes take 10 to 30 ms, the gauge lags up to 25 ms, network 2 ms each way. Refused requests are dropped and pause that router for up to 250 ms. Freshness bound is max(2 s, 2 x poll).

Poll 1 s, load 95%. Mean [lowest, highest seed]. "Unused" = % of slots free while requests wait. "Refused" = % of sent requests.

| request time | routers | RFC unused | proposed unused | RFC refused | proposed refused |
|---|---|---|---|---|---|
| 0.5 s | 1 | 20.6 [19.5, 23.2] | 0.6 [0.5, 0.7] | 0 | 0 |
| 0.5 s | 2 | 11.3 [9.4, 14.6] | 6.4 [5.5, 7.9] | 7.0 [4.4, 9.5] | 4.5 [2.7, 6.5] |
| 0.5 s | 4 | 8.8 [7.9, 11.5] | 6.1 [5.6, 7.2] | 7.5 [6.6, 8.8] | 6.3 [5.7, 7.0] |
| exponential 4 s | 1 | 4.1 [2.6, 5.2] | 0.2 [0.1, 0.3] | 0 | 0 |
| exponential 4 s | 2 | 1.5 [0.8, 1.9] | 0.6 [0.3, 0.8] | 4.1 [2.1, 6.8] | 3.4 [1.9, 5.2] |
| exponential 4 s | 4 | 1.1 [0.8, 1.8] | 0.6 [0.4, 1.0] | 5.3 [3.8, 7.8] | 5.4 [4.1, 7.4] |

Which simple rule wins where:
- **70% load:** RFC and net forms barely differ (under 1 point).
- **One router, no other traffic:** the local ledger alone, net and decay are all near perfect. The RFC loses 1.4 to 28 points of capacity, more with longer polls and shorter requests.
- **Two or four routers:** `L_min` form over plain net: plain net raised refusals by over 1 point in 6 of 48 cells (up to 3.0), the `L_min` form in none. Local-only and decay refuse far more.
- **Router count known and scrapes fast:** `share` refuses least (7.0% to 0.4% at 0.5 s, two routers) but with 100 to 500 ms scrapes it leaves about 34% of slots unused. Not recommended as is.
- **Live** has the lowest refusals of the count-free rules in places, but leaves more slots unused than the RFC everywhere.
- **Slow scrapes (100 to 500 ms), lost samples (20%), limits 16 and 256, 30% direct traffic, baseline at start or receipt:** the `L_min` form keeps its lead on unused slots.
- **Burst of 128 at 64 slots, one router, 4 s requests:** longest gap with a free slot and a waiter was 0.49 / 0.98 / 1.95 s (median) at 0.5 / 1 / 2 s polls for the RFC, and 0.17 / 0.16 / 0.00 s for `L_min`. With four routers all rules except `share` overshoot at once.

Hold and refresh from section 5 (one router, 0.5 s requests): RFC unused goes 20.6 to 9.7 (250 ms recheck, 500 ms refresh) and to 0.6 (100 ms each). At 4 s: 4.1 to 1.5 and 0.1. With the hold on, served throughput at 4 s no longer differs consistently across seeds.

## Predictions
1, 2, 4 and 5 held. **3 was wrong**: I expected net to refuse more than the RFC. The median change was slightly negative, probably because the RFC queues behind a full sample and then releases together. **6 was not seen**: the smallest-to-largest router share of the `L_min` form was at most 0.07 below the RFC's and the median difference was 0, but routers had equal arrivals, so this was a weak test.

Kill rules: K1 passed (22 of 24 one-router cells cut by 2 points or more). K2 triggers for the 100 ms setting only, and is stated in the comment. K3 not triggered. K4: one draft statement (`share` never overshoots) was false and corrected to `R-1`.
A model flaw found in the first quick run was fixed; see the note in PREDICTIONS.md.

## Prior work (read in source on 2026-12-26)
- **SMG** (cited by the RFC): the same formula as the RFC, `max(local, reported + growth)`, but reads its baseline from a timestamped history of local load at the sample time.
- **SGLang router**: ranks workers by waiting + running + local requests sent since the snapshot and still in flight. Its worker also exposes, per rank, the count released since the snapshot, which is the separate-counter form. One policy allows 50 ms of dispatch grace.
- **llm-d router**: with an engine load metric configured, token load = engine gauge + unreleased local dispatches after the scrape, 2 s maximum age. Its README notes that dispatches during a scrape can be lost until the next one.
- **Ray Serve**: caches a replica's queue length, adds 1 on send and subtracts 1 on finish (net with no floor), and probes again when the cache says full.
- **production-stack**: load-aware routing uses the router's own request counts, not the delayed engine scrape.

SGLang and llm-d use these values to rank workers or as token load, so the `live` rows here do not measure those projects.

## Limits
Request time does not depend on batch size, the limit counts what the gauge counts, routers have equal load, refused requests are not retried, and `P` is always 0.

Contribution rules: the intent and independent-review gates apply to pull requests. AI use is disclosed in the comment.
