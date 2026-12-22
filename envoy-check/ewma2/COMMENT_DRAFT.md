@anton-oai, about open items 1 and 2 from @carrollco's last comment (the latency step, and growth under sustained overload): in simulation, one probe-free change fixes both. It uses only the limit changes the controller already makes.

**Idea: the controller's own limit moves are the probe.** After warm-up, keep a reference `(limit, sample RTT)`. On each window with a sample:
- **Limit fell to 0.85x the reference or below.**
  - If the sample is still at least 0.9x the reference RTT, the latency did not follow the cut, so it is not our queueing. Set `baseline = sample` and lift any freeze. This is the recovery path the latency step needs, in place of Gradient's minRTT probe.
  - Otherwise it was queueing: freeze.
- **Limit rose to 1.15x the reference or above.** If the sample is at least 1.1x the reference RTT, the latency followed the raise, which is queueing: freeze.
- After either test, the reference becomes the current `(limit, sample)`. Otherwise it stays.
- **Freeze** means the baseline may still drift down, but not up, until a later cut test finds the latency intrinsic.

So upward baseline movement then comes only from a cut test that finds the latency intrinsic, not from the 300 s drift. That drift is what lets the baseline follow queueing delay up under overload. The freeze is on most of the time: steady runs record 1 to 9 freezes. Slow intrinsic drift with no cut is therefore the case to watch. I tested a 1x to 2x ramp over 30 minutes at 35% load: no refusals, same as `8779f4b`.

**Results.** These come from my Go port of `ewma_controller.cc` at `8779f4b`, not an Envoy build.
- Quantiles are exact, not circllhist.
- One proxy, a backend with 64 workers and a FIFO queue, Poisson arrivals with no retries.
- Defaults, 3 seeds; ranges are across seeds.

| case | `8779f4b` | with the change |
|---|---|---|
| backend 2.5x slower at 35% load, 80 ms | 87.2-87.7% refused for 5 min, 440-460 s to under 1% | 0.0-0.1% refused, 0-10 s |
| 2x load for 2 h, 80 ms | limit 1000, admitted median 1.25 s | limit 109-110, median 131-140 ms |
| 2x load, 1 s backend | limit 1000, median 15.6 s | limit 94-111, median 1.4-1.7 s |
| 2x load, 10 s backend | limit 1000, median 156 s | limit 82-84, median 12.2-12.9 s |
| 2x load, noisy Alibaba trace (unloaded median about 30 ms) | limit 545-586, median 581-609 ms | limit 89-92, median 61-63 ms |
| 2x load, backend 2x slower at 30 min | limit 330-344, median 670-685 ms | limit 104-105, median 282-283 ms |
| 2x load, then 35% load, then backend 2.5x slower | 0-7.9% refused, 0-410 s to under 1% | 0.0-0.1%, 0-10 s |
| backend 2.5x faster at 35% load | 0.00% refused | 0.00% refused |
| steady 70% load, 80 ms / 1 s / 10 s | 0.0% refused at the end; cold start 60-950 s | same; one trace at 1 s was 0-10 s slower to cold-start |

Under overload both versions refuse the same share (about 50%). The change does not refuse more; it keeps the admitted queue short.

**Sensitivity.** I also tried cut thresholds of 0.80 and 0.90, raise thresholds of 1.10 and 1.20, and RTT thresholds of 0.85/1.05 and 0.95/1.15. The latency-step and 2 h overload rows kept the same outcome at every setting.

**What did not work.** A version with only the cut test fixed the latency step but left overload unchanged, because the limit only rises under overload. Adding the raise test with a 120 s freeze halved the climb (limit 341 vs 641 at 1 h) but still reached 1000 by 2 h. The lasting freeze above was chosen after seeing those runs. I then wrote down pass criteria for 7 more cases before running them: rows 3 to 8 and the slow ramp. All 7 passed.

**Not covered yet:**
- A real Envoy build and circllhist.
- Fast oscillating load.
- A comparison with Gradient on these cases.
- Long RTTs relative to the 1 s window right after a cut, where requests admitted before the cut are still finishing. One median sample decides the test there.
- A shared backend whose queue is fed by other clients. There a cut cannot lower the latency, so it is treated as intrinsic. That may be the right answer, but it is worth a test.

If this direction fits the PR, I can send it as a commit to your branch with unit tests for the latency step and sustained overload (item 3). Or would you rather keep the PR as is and treat this as a follow-up?

Disclosure: the change, the simulation and this comment were developed with AI assistance (Claude).
