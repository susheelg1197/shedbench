# Does a request limit tuned on one set of requests suit the next?
Replay of vLLM's scheduler, Dec 29, 2026: prefix caching on, blocks of 32 tokens, bursts of 128 requests, 12 fresh sets per workload (chat from the Azure trace, long answers synthetic). **Time is modelled, not measured.** For each set the best request limit between 16 and 60 (steps of 2) was found and then used on every other set. The 5% watermark was not tuned. [Script](limits_transfer.py), [every run](limits_transfer.json).

| Gain over the default, mean of sets | Chat | Long answers |
|---|---|---|
| 2% watermark | +2.7% | +6.2% |
| 5% watermark | +2.9% | +8.1% |
| Best limit, tuned on the same set | +2.2% | +6.6% |
| Limit tuned on another set of the same workload | +0.8% | +5.5% |
| Limit tuned on a set of the other workload | +0.8% | +3.8% |

- The best limit moved from 24 to 46 between chat sets and from 28 to 38 between sets of long answers.
- A limit from another set of the same workload was ahead of 5% in 7 of 264 cases, and up to 5.1 (chat) and 5.2 points (long answers) behind.
- It was slower than the default in 18 of 132 chat cases, by up to 1.6%. The 5% watermark was not slower on any of the 24 sets.

Four predictions were written down before the replay, but not published first: moved limits 0.5 to 3 points behind on average (75%), at least one case 4 or more behind (70%), chat's limits 3 or more behind on long answers (80%; it was 4.3), 5% never more than 0.5% slower than the default (85%). All four held.

**Where a limit wins.** On 120 equal requests with 1,000 answer tokens each, the same model puts the best limit (25) ahead of 5%, +10.2 against +7.4%: when all requests are alike, the right number does not move. Timed runs of this and of the tuned limits: [LIMITS-PLAN.md](LIMITS-PLAN.md).

**Not covered.** Steady arrivals, a GPU's cost per step, sets larger than 128 requests.
