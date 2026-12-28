# Second round: results (December 28, 2026)

**The age of the count matters more than the formula.** With 2 or 4 routers, a gauge that shows new requests 0.1 s late refuses almost as many requests as no gauge at all, whichever formula is used. With an exact count both formulas refuse fewer, and `max(L, E + L - L_min)` is ahead of the RFC form in three of the four settings and level in the fourth.

Simulation only: limit 64, poll 1 s, load 95%, 20 seeds. No real vLLM was run.

Refused, % of sent requests / unused, % of slots free while requests wait:

| Request time, routers | No gauge | 0.1 s late, RFC | 0.1 s late, `L_min` | Exact, RFC | Exact, `L_min` |
|---|---|---|---|---|---|
| 0.5 s, 2 | 9.9 / 6.9 | 9.5 / 7.0 | 9.5 / 7.1 | 7.2 / 11.1 | 4.7 / 6.3 |
| 0.5 s, 4 | 7.8 / 4.2 | 7.8 / 4.2 | 7.8 / 4.2 | 7.2 / 8.0 | 6.3 / 5.8 |
| 4 s, 2 | 6.5 / 0.1 | 6.1 / 0.4 | 6.0 / 0.3 | 4.1 / 1.5 | 3.4 / 0.6 |
| 4 s, 4 | 6.8 / 0.1 | 6.5 / 0.3 | 6.5 / 0.2 | 5.3 / 1.1 | 5.4 / 0.6 |

The gain is not free: in three of the four settings the exact count leaves 0.3 to 1.6 points more slots unused than the late gauge under `L_min`, and 0.8 to 4.1 points more in all four under the RFC form. Paired differences by seed are in `posthoc2.txt`. The "no gauge" column and the pairing were added after seeing the results.

## Predictions
| | Result | |
|---|---|---|
| Q1 | refusals 4.7 to 9.9 | held |
| Q2 | 9.9 against 9.9 | **failed** |
| Q3 | 6.9 against 6.9 | **failed** |
| Q4 | 3.4 to 6.5 (2 routers), 5.4 to 6.8 (4) | **failed** |
| Q5 | 3.0% | held |
| Q6 | RFC 3.8 against 3.0 | **failed**: the RFC form refused more |
| Q7 | 0.0% | held |
| Q8 | 21.8 against 0.7 | held |
| Q9 | 6.0 against 6.6, and 5.5 against 5.5 | held |

Five held, four failed. The withdrawal rule was not met, because the alternatives refused slightly less in cell C, but with the late gauge the two formulas are equal for practical purposes.

## Cancelled requests: a correction
Our first comment said a cancelled request should stay charged until a later sample. That depends on which limit is meant.
- **The frontend limit (`max_num_queued_reqs`), Rust frontend:** wrong. Read in vLLM at `1bb2b81`: a cancelled request leaves the registry, which frees its admission slot, before the abort is sent to the engine. Keeping it charged only wastes slots (21.8% unused against 0.7% with one router and 0.5 s requests, 20% cancelled).
- **A rank window over scheduler slots:** still needed if cleanup is slow. With 0.5 s cleanup, one router: 2.8% refused if released at once, 0.0% if kept, but 19.2% unused against 13.2%.

## Where an exact count exists
`Admission` in vLLM's Rust frontend (`rust/src/llm/src/admission.rs`) already holds the two counters it checks: unfinished requests and prefill backlog tokens. As read on December 28, neither vllm-project/vllm#67771 (`GetLoad`, from scheduler stats) nor #78068 (`admission_limits`, static) reports them.

## Limits
`late` delays only arrivals in the gauge, not departures. The model's limit counts every request that is present, so parts B (cleanup above 0) and C describe a limit held until engine cleanup, not the Rust frontend's. Requests have fixed times, refused requests are not retried, routers get equal load. An error in the first version of `sim2.py` (requests sent at the same instant were counted once) was found and fixed before the predictions were published; `check2.py` compares the gauge with a direct recount.

Run: `python3 check2.py`, `python3 run2.py` (2 minutes on 8 processes), `python3 posthoc2.py`. Written with an AI assistant.
