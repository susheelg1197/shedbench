# EWMA controller (Envoy #47989 @ 8779f4b): one mechanism for both open gaps. Written Dec 21, before any run.
Idea ("the cut is the probe"): the controller can tell queueing from a slower backend without probing.
After it cuts the limit by >= 10%, look at the next RTT sample. If the RTT did not fall (>= 0.9x the pre-cut RTT),
the latency is not caused by our concurrency -> rebase the baseline to the sample (fixes the latency step).
If the RTT did fall, it was queueing -> freeze upward baseline drift for 120 s (fixes growth under sustained overload,
which comes from the baseline following queueing delay up with a 300 s half-life).

Setup: Go port of 8779f4b (exact quantiles), 64 workers, defaults, 3 seeds, Alibaba-trace service times scaled.
Baseline check first: the port must reproduce carrollco's numbers for 8779f4b in shape:
 B1 latency step at 35% load, x2.5: limit falls to near 3, >50% refused in the 5 min after the step, minutes to recover.
 B2 2x load for 2 h: limit keeps climbing (>= 500 by 2 h), admitted median RTT >= 10x unloaded.
Predictions for the fix:
 F1 latency step: refused in the 5 min after the step < 20% (vs B1), back under 1% within 2 min.
 F2 2x overload: limit stays within 2x of the capacity point (~64 x 1.25) for the whole 2 h; median admitted RTT < 3x unloaded.
 F3 no regressions: steady 80 ms and 1 s and 10 s responses: same refused % within 0.5 points; cold start time within 10%.
Kill rule: if F1 and F2 both fail after one round of tuning, drop the idea and report it as a negative result.

# Round 1 results (Dec 21, ~12:10)
B1 reproduced: 87% refused 600-900 s, settle 440-460 s (carrollco: 86%, ~8 min). B2 reproduced: limit 1000, admitted median 1.25 s (15x).
F1 HELD: fix refused 0.0-0.1%, settle 0-10 s, one rebase per run, 6 of 6 runs.
F2 FAILED: overload unchanged (limit 1000, 1.25 s). Cause: the limit never falls 15% during the overload climb, so the cut test never fires.
F3 HELD: steady 80 ms / 1 s / 10 s identical outputs.
Round 2 (one tuning round, per kill rule): add the mirror test, 'the raise is the probe': if the limit rose 15% since ref and the RTT rose >= 10%, that is queueing -> freeze upward baseline drift 120 s. Prediction F2 unchanged; F1, F3 must still hold.

# Round 2 results
F1 HELD again (0.0-0.1%, settle <= 10 s). F3 HELD (steady outputs equal; raise test fires 1-9 times in steady runs with no effect).
F2 FAILED: limit 341 at 1 h (vs 641) but 1000 at 2 h, median 1.25 s. Kill rule for F2 as written is reached: the two-test design does NOT fix overload growth.
Cause seen: the freeze lapses after 120 s because once frozen the limit stops rising, so no new raise test fires.
Exploratory variant (not a pre-registered prediction): freeze lasts until a cut test says 'intrinsic' (rebase).

# Exploratory variant results (lasting freeze until a cut says intrinsic)
Overload 2x for 2 h: limit holds 109-110 (capacity point ~80; within 2x), admitted median 131-140 ms (1.6-1.75x unloaded) vs 1000 and 1.25 s. Step: still 0.0-0.1% refused, settle <= 10 s. Steady: unchanged refused/settle; one steady 10 s run rebased once (harmless).
Not yet a confirmed result: it was chosen after seeing data. Before offering it: (1) pre-register and run adversarial cases: backend slows DURING overload; load drops then backend slows; noisy (Alibaba) traces under overload; slow 10 s backends under overload; (2) compare with Gradient controller on the same cases.

# Adversarial tests for the lasting-freeze variant. Pre-registered Dec 21 06:25, before any run.
A1 2x load from 300 s; backend 2x slower from 1800 s; 3600 s. Pass: limit at end 64-250; admitted median in last 10 min < 480 ms (3x the new unloaded 160 ms).
A2 2x load 300-1500 s, then 35% load, backend 2.5x slower from 2400 s; 3600 s. Pass: refused 2400-2700 s < 20%; settle after 2400 < 120 s.
A3 2x overload, noisy Alibaba trace, 80 ms mean, 2 h. Pass: limit at end <= 300; admitted median < 3x the unloaded median of the same trace.
A4 2x overload, 1 s mean, constant, 2 h. Pass: limit at end <= 300; admitted median < 3 s.
A5 backend 2.5x FASTER at 600 s, 35% load. Pass: refused after 600 s stays < 1%.
Each against 8779f4b on the same seeds. Expect 8779f4b to fail A1, A3, A4 (growth) and pass A5.

# Adversarial results (06:35): 5 of 5 pre-registered cases PASS, 3 seeds each.
A1 PASS: limit end 104-105, admitted median 282-283 ms (< 480). 8779f4b: limit 330-344, 670-685 ms.
A2 PASS: refused 2400-2700 s 0.0-0.1%, settle 0-10 s. 8779f4b: 0-7.9%, settle 0-410 s.
A3 PASS: limit 89-92, admitted median 61-63 ms vs unloaded median 30 ms (2.1x < 3x). 8779f4b: limit 545-586, 581-609 ms (about 20x).
A4 PASS: limit 94-111, median 1.42-1.72 s (< 3 s). 8779f4b: limit 1000, 15.6 s.
A5 PASS: 0.00% refused, same as 8779f4b.
Refusal rates under 2x overload are the same for both (about 50%, 75% when also slower): the fix does not refuse more, it keeps queues short.
Still open before offering: run the real C++ (not done; earlier the app refused compiling the PR's C++), Gradient controller comparison, a burst/oscillation check.

# Reviewer round (06:50). Pre-registered before running:
B1 10 s backend under 2x overload, 2 h+: pass if limit at end <= 300, admitted median < 30 s, and the fix is not worse than 8779f4b on refusals.
B2 slow drift: backend latency ramps 1x -> 2x linearly over 1800 s at 35% load (no 15% cut expected): pass if refused from 300 s on < 1% (8779f4b too).
B3 thresholds: cut 0.80/0.90, raise 1.10/1.20, RTT 0.85/0.95 and 1.05/1.15: the step and 2x-overload cases must still pass F1/F2 at every setting.
B1 PASS (limit 82-84, median 12.2-12.9 s vs 1000 and 156 s). B2 PASS (0.00% both). B3 PASS at all 6 threshold settings (seed 1 shown in results_sens.txt).

# carrollco's sale scenario (shared database). Pre-registered Dec 21 10:35, before running.
Backend: 64 workers, FIFO. Our traffic goes through the limiter; external traffic hits the same backend directly.
Cases (constant 80 ms service): S1 ours 0.5x + external 1.5x of capacity; S2 ours 0.2x + external 1.8x; S3 ours 1.0x + external 1.0x. 2 h each.
Metric: our goodput = completed within a 1 s timeout / offered; also median of our admitted RTT and the limit.
Rules: 8779f4b; "0.9" (posted); "third" (reset only if the RTT fell by less than a third of the cut fraction).
Predictions:
 P1 With external load dominant (S2), no rule can keep our latency low (the queue is not ours): all three have goodput within 10 points of each other.
 P2 In S1 and S3, "third" fires fewer resets than "0.9" and is at least as good on goodput.
 P3 8779f4b grows the limit in all three (as in the 2 h overload case) and has the worst median RTT in S3.
Model fix before any valid S-run: with external load uncontrolled and no abandonment the shared FIFO grows without bound (2300 s waits), which no real backend allows. Added: the backend drops any request that waited in its queue more than 1 s (ours counts as a failure and frees its slot). Predictions unchanged.
S1-S3 results (11:00): P1 HELD trivially and the scenario is degenerate. With uncontrolled external load at >= 1x capacity, the shared queue sits at the 1 s drop point whatever the proxy does: our goodput 0.0% under all three rules, our median 1.08 s. P2 cannot be judged (identical outcomes; 1-2 resets per run under both test rules). P3 held for S3 (8779f4b at limit 1000), and all rules reach 977-1000 in S1/S3.
Added after seeing S1-S3 (pre-registered before running them): S4 ours 1.0 + ext 0.5, S5 ours 0.7 + ext 0.5 (total 1.5x and 1.2x; shedding ours CAN bring the backend under capacity: carrollco's case).
 P4 8779f4b: limit grows, our goodput < 20%. rule0.9 and third: goodput > 30%, with third >= rule0.9.
S4/S5 results: P4 HELD. 8779f4b goodput 0.0-0.2% (limit 1000, median 1.08 s). rule0.9 and third identical: S4 49.9-50.0% (max possible 50%: ext uses 0.5 of capacity, ours offers 1.0), median 163-172 ms, limit 67-71; S5 71.3-71.6% (max 71.4%), median 125 ms, limit 50-54.

# carrollco's in-between case (pre-registered 11:30, before running): ours 0.3 + others 0.8 (x capacity), plus 0.4+0.7 and 0.2+0.9.
Max goodput for us: total 1.1x; if we shed to 0.2 the backend is at capacity, so the max is about 0.2/0.3 = 67% (0.4+0.7: 75%; 0.2+0.9: 50%).
 P5 8779f4b: limit grows, our goodput far below the max (< 20%).
 P6 rule0.9: resets fire (as carrollco expects), goodput clearly below the max, at most 20 points better than 8779f4b.
 P7 third: fewer resets than rule0.9 and higher goodput.
Results (11:40), 3 seeds:
S6 0.3+0.8 (max about 67%): 8779f4b 0.0%. rule0.9 42.9 / 66.4 / 65.8%, third 42.9 / 66.4 / 67.0%. Resets fired 4-7 per run; seed 1 stayed at limit 594 with 1.07 s median under both rules.
S7 0.4+0.7 (max 75%): 8779f4b 0.0%; both rules 74.8-75.2%.
S8 0.2+0.9: 0.0% for all three (shedding ours cannot bring the backend below capacity in time; resets 4-5 per run).
P5 HELD. P6 FAILED in the good direction: the rule did much better than predicted (2 of 3 seeds near the max), but carrollco's concern is real: resets do fire in the in-between case and one seed got stuck at 43%. P7 FAILED: third is identical in 2 of 3 seeds and only slightly better in one.

# Real-file check (pre-registered Dec 21 13:35, before building or running)
Setup: ewma_controller.cc at 8779f4b compiled UNCHANGED (and, separately, with ewma_limit_move_probe.diff) against libcircllhist py-0.3.2 (Envoy pins 0.3.2), with small stand-ins for the timer, clock, stats and config (defaults: 1 s interval, 300 s half-life, 10 warmup windows, p50, 25% buffer, min 3, max 1000, initial 3). A C++ copy of the Go simulator drives it (same model; different random numbers). The backend queue timeout is off except in the shared-database cases (1 s), as in the posted runs.
Predictions:
 R1 Unchanged file reproduces the posted failures: step x2.5 refused >= 80% over 600-900 s and settles >= 300 s; 2x overload (80 ms) limit reaches >= 900 by 3600 s.
 R2 Patched file reproduces the posted fixes: step refused <= 2%, settle <= 30 s; 2x overload limit <= 150 at 3600 s and 7490 s.
 R3 Shared S4 (ours 1.0 + ext 0.5): unchanged goodput <= 1%; patched >= 45%. S6 (0.3 + 0.8): unchanged <= 1%; patched mean of 3 seeds >= 40%.
 R4 Where the Go port and the real file differ, the cause is circllhist's binned median (bins ~10% wide); differences in limits stay within 20%.
Real-file results (13:55), 3 seeds, file results_realcc.txt in ../realcc:
 R1 HELD: unchanged file step refused 87.3-88.1%, settle 450-460 s; 2x overload limit 221 at 1790 s and 1000 at the end, median 1.25 s.
 R2 HELD: patched step refused 0.0-0.1%, settle 0-10 s; 2x overload limit 109-118 (end 109-117), median 138-148 ms.
 R3 HALF FAILED: S4 held (unchanged 0.0-0.1%, patched 50.0% = the maximum). S6 (carrollco's in-between case) FAILED: patched 0.0 / 1.7 / 30.1% (mean 10.6%, max about 67%); 2 of 3 seeds stayed at limit 621-630, as stuck as the unchanged file (0.0%). The Go port gave 43 / 66 / 66%.
 R4 HELD for limits outside S6 (A3 trace 87-94 vs Go 89-92; A4 1 s 91-95 vs 94-111). S6 is the exception: the real file's binned median makes the in-between case much worse than the port suggested.

# Why S6 differs (pre-registered 14:25, before running)
Hypothesis H1: S6 is bimodal in both implementations (each seed either gets stuck near limit ~620 with ~0% goodput, or recovers to ~65%), and the port/real-file gap is 3-seed luck. Alternative H2: the real file's binned median causes it (real file stuck far more often).
Run 10 seeds of S6 in each. Prediction (H1): both show some stuck and some recovered seeds, and the stuck fractions differ by at most 4 of 10. If the real file is stuck in >= 5 more seeds than the port, H2.
Result (14:40): H1 HELD. 10 seeds, goodput % (max about 67):
 real file: 0.0, 1.7, 30.1, 7.5, 66.5, 66.8, 10.1, 66.7, 66.6, 66.7 -> mean 38.3; stuck (<15%) 4/10
 Go port:  42.9, 66.4, 65.8, 66.5, 66.8, 0.0, 0.0, 4.7, 38.5, 25.7 -> mean 37.7; stuck 3/10
Both are bimodal and agree; the 3-seed gap was luck, not the binned median. My posted guess about the binned median is not supported, and "the port was too optimistic" was wrong: with 3 seeds the port happened to draw good ones.

# Anton's backend overload hint (pre-registered Dec 21 15:30, before running)
Model: the backend marks a response "overloaded" when its queue is non-empty as the response leaves. Each window, if more than half of our responses carry the mark, upward baseline moves are frozen (Anton, Dec 16: "freeze upward baseline adjustments"). Variants: hint on 8779f4b ("hint"), and hint plus the limit-move rule ("both").
Predictions, 10 seeds for S4/S6, 3 for the rest:
 H1 S6 (0.3 ours + 0.8 others): hint mean goodput >= 55% (rule alone was 37.7%), at most 1 stuck seed.
 H2 S4 (1.0 + 0.5) and 2x overload 80 ms: hint matches the rule (goodput >= 49%; limit <= 150).
 H3 step x2.5 at 35% load (backend 87.5% busy after the step, so a queue forms some of the time): the hint does NOT fix it alone (refused >= 20% over 600-900 s) if queue marks exceed half the responses; "both" fixes it (<= 2%).
Results (15:55): H1 HELD (hint S6: 66.2-66.7% in all 10 seeds, the maximum; rule alone 37.7%). H2 HELD (S4 50.0%; 2x overload limit 84-90, 105 ms, better than the rule's 109-110 and 131-140 ms). H3 HELD (hint alone leaves the step at 87.2-87.7% refused, same as 8779f4b; "both" 0.0-0.1%).
Unpredicted: "both" is WORSE than hint alone in S6 (mean 53.1%, 1 stuck): the rule's rebase sets the baseline to the sample even while the backend says it is overloaded.
Next, pre-registered 15:55 before running: "gated" = both, but a rebase is not allowed in a window the hint marks overloaded. Predict: S6 >= 65% in at least 9 of 10 seeds; S4 50%; step <= 2% refused; 2x overload limit <= 100.
Gated results (16:05): ALL HELD. S6 66.2-66.7% in 10/10 seeds; S4 50.0-50.1%; step 0.0-0.1% refused, settle 0-10 s; 2x overload limit 84-90, 105 ms.

## Dec 22, 14:35 - recovery-only variant on the real file (written before building)
Variant "recovery": keep only the cut test of the limit-move probe (limit fell >= 15% but sample RTT stayed >= 0.9x: reset the baseline to the sample). No baseline hold, no raise test. Purpose: a follow-up that fixes the slowdown failure without touching the overload behavior the maintainer chose to document.
Q1 Step x2.5 at 35% load (constant and trace, 3 seeds): refused 600-900 s <= 2%, settle <= 30 s (same as the full patch).
Q2 2x overload, 80 ms: behaves like the unchanged file (limit >= 900 at the end, median >= 1 s). The variant must NOT claim to fix overload.
Q3 A3/A4 overload: limit end within 25% of the unchanged file (no new harm).
Q4 S4 shared: goodput <= 5% (like unchanged), because the fix for S4 came from the hold, which this variant drops.
Kill rule: if Q1 fails, the cut test alone is not the fix and the follow-up needs the hold too.
Results (real file, 3 seeds, results_recovery.txt):
Q1 HELD: step refused 0.0-0.1%, settle 0-10 s (unchanged file: 87-88%, 450-460 s).
Q2 HELD: 2x overload identical to the unchanged file (end limit 1000, median ~1.25 s).
Q3 PARTLY FAILED: A4 identical; A3 (noisy Alibaba trace overload) end limit 616/665/715 vs 515/477/549 unchanged (+20%, +39%, +30%) and median 718-776 ms vs 571-587 ms (+25-32%). Under noisy overload the cut test fires on noise and lifts the baseline, so the runaway gets a little faster.
Q4 HELD: S4 0.0% (like unchanged).
Next: gate the reset so noise-driven cuts do not count (e.g. require the cut to persist for 2 windows, or a minimum RTT rise relative to the pre-step baseline). Pre-register before running.

## Dec 22, 15:00 - recovery-gated variant (written before building)
Same as "recovery", plus the reset needs the sample RTT to be at least 1.5x the current baseline (a lasting slowdown, not trace noise around a creeping baseline).
G1 Step x2.5 (constant and trace): refused <= 2%, settle <= 30 s (2.5x step clears the 1.5x gate).
G2 A3 noisy overload: end limit and median within 10% of the unchanged file (515/477/549; 571-587 ms).
G3 2x overload, A4, S4, S6: identical to the unchanged file within 5%.
Kill rule: if G1 fails, 1.5x is too strict for a 2.5x step; if G2 fails, the noise is not the cause and the variant is set aside.
Results (results_gated.txt):
G1 HELD: step refused 0.0-0.1%, settle 0-10 s.
G2 FAILED: A3 end limit 616/577/622 vs 515/477/549 unchanged (+12-20%); median 634-718 ms vs 571-587 ms (+11-22%). The gate helped two seeds but did not bring A3 within 10%.
G3 HELD: 2x overload, A4, S4 and S6 identical to the unchanged file.
Reading: the A3 harm is not only trace noise. Under overload, a cut whose latency stays high looks the same as a backend slowdown (the open problem, without probes). Per the kill rule, gating is set aside. A recovery-only follow-up has to state the trade: 87% refused for ~7.5 min -> 0.1% after a slowdown, against a 25-32% higher median (11-22% with the gate) in the already-documented noisy-overload runaway. The full patch (with the hold) avoids that trade but is the heuristic the maintainer declined.

## Dec 22, 18:30 - load/step sweep on the real file (written before running), answering the critic's "one load, one step"
Cases where the backend stays below 95% utilisation after the step (load x step): 20% x1.5, 20% x2.5, 20% x4, 35% x1.5, 60% x1.5; constant service time, 3 seeds, orig vs recovery.
W1 Unchanged file refuses >= 50% over 600-900 s in every case with step >= 2.5x; with a 1.5x step it refuses less (expected 10-80%, lower confidence).
W2 Recovery variant: refused <= 2% and settle <= 30 s in every case.
W3 A 4x step at 20% load is the hardest for the 0.9x test (the sample right after the cut is far above the reference); still expect W2 to hold.
Kill rule: any case where the variant refuses more than the unchanged file goes into the issue as a limitation.
Results (results_sweep.txt, real file, 3 seeds):
W1 HALF FAILED: steps >= 2.5x HELD (20% x2.5: 82.5-82.7% refused, settle 390-400 s; 20% x4: 90.4%, 570 s). 1.5x steps are milder than I predicted: 20% load 0.1% (the 10-80% prediction FAILED), 35% load 3.9-4.1% (FAILED, below 10%), 60% load 17.3-17.5% (held), settling in 0-70 s, 160 s and 220-230 s.
W2 HELD: the recovery variant refused 0.0-1.0% in every case, settling in 0-30 s.
W3 HELD: 20% x4 is the hardest case: 0.9-1.0% refused, 30 s to settle (unchanged: 90.4%, 570 s).
No case where the variant refuses more than the unchanged file.
