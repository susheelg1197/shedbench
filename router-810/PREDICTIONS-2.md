# Second round: slow gauges, cancelled requests, other traffic (December 28, 2026, before the runs)

Section 4 of the RFC now lists `P + max(L, E + L - L_min)` as an alternative and asks to evaluate reporting lag, cancellation and new traffic through other routers before using either estimate. This round does that in simulation, with `sim2.py`.

**What is new in the model**
- `late`: a request the worker has accepted counts against its limit at once, but shows in the gauge only after this many seconds. In 22 vLLM runs of ours on a T4 (Qwen, chat lengths, loads 0.85 to 1.4 of capacity) a new request waited 92 to 217 ms on average, and 1.7 s at most, for the running step to end before the scheduler saw it. A faster GPU has shorter steps.
- `cancel`: a share of requests is cancelled at a random point. The router's count drops at once; the engine frees the slot `cleanup` seconds later.

**Rules compared**
- `rfc`: `max(L, E + max(0, L - L0))`
- `netmin`: `max(L, E + L - L_min)`, our earlier suggestion
- `keep`: netmin with a slightly wider window, and a cancelled request stays charged until a sample whose window starts after the cancel
- `young`: keep, plus this router's own requests that were younger than `late` when the scrape started
- `rfckeep`: the RFC form with cancelled requests kept charged

**Runs.** Limit 64, poll 1 s, load 95%, request time exponential with mean 0.5 s or 4 s, 300 s, 20 seeds.
- A: `late` 0, 0.1, 0.5, 1.5 s with 2 and 4 routers
- B: 20% cancelled, cleanup 0, 0.5, 2 s, with 1 and 4 routers
- C: `late` 0.1 s and 20% cancelled with cleanup 0.5 s, with 1, 2 and 4 routers
- D: 8 routers; and one router with half of the traffic going around it

**Seen before publishing this:** short checks of the code with single seeds. They showed (1) `keep`, one router, 0.5 s requests, 20% cancelled: 19 to 22% of slots unused, and about one request in ten thousand refused; (2) seed 99, 4 routers, 0.5 s requests, `late` 0.5 s: all rules gave the same 7.4% refused and 3.9% unused, because every estimate read far too low. Seed 99 is not among the 20. The predictions were written before (2) and are unchanged; (2) makes Q1 to Q3 look less likely.

| | Prediction | Probability |
|---|---|---|
| Q1 | A, 0.5 s requests, 2 routers: `late` 0.5 s raises the refusals of `netmin` by at least 1 point over `late` 0 | 75% |
| Q2 | Same cell: `young` refuses at least 1 point less than `netmin` | 65% |
| Q3 | Same cell: `young` leaves at least 3 points more slots unused than `netmin` | 65% |
| Q4 | A, 4 s requests, `late` up to 0.5 s: refusals of `netmin` rise by less than 1 point | 60% |
| Q5 | B, 1 router, 0.5 s requests, cleanup 2 s: `netmin` refuses at least 2% | 75% |
| Q6 | Same cell: `rfc` refuses less than half of what `netmin` does | 70% |
| Q7 | Same cell: `keep` refuses less than 0.5% | 85% |
| Q8 | B, cleanup 0: `keep` leaves at least 5 points more slots unused than `netmin` at 0.5 s requests and 1 router | 85% |
| Q9 | D, 8 routers: refusals of `netmin` and `rfc` are within 1 point | 60% |

**What each result means for the RFC**
- Q5 holds: we say that our formula is unsafe with cancellations unless they are kept charged, and that the original is safer there if Q6 holds as well.
- Q1 holds: we say that the estimate must know which of the router's own requests the gauge can already show.
- Q7 fails: we do not recommend `keep`.
- If `rfc` is at least as good as every alternative on refusals and within 2 points on unused slots in cell C with 2 and 4 routers, we withdraw the suggestion for real deployments.
- Results are posted whatever they are.
