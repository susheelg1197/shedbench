# Real Envoy 1.40.2: overload, recovery, repeats, and a formula for the bias (Dec 16, 2026)

**Note, December 29, 2026:** every "filter off" row under overload here had Envoy's request limits raised from 1,024 to 10,000. With Envoy's own limits at most 0.24% timed out and the server did 98 to 100% of its possible work, at a median of about 2.5 s ([results](../../repro/envoy/default-cap/RESULTS.md)).

Setup: as in `../envoy-trace` (64 workers, mean 80 ms, Poisson arrivals, one machine). Settings differ only where named:
docs = Envoy's current documentation example (50 samples, default 25% buffer); rc200/rc500 = 200/500 samples; buf50 = 50% buffer; off = filter off.

## 1. Overload and recovery (one run per cell)
Loads: 70% for 330 s, 150% for 210 s, 70% for 360 s; first 30 s of each dropped. Four latency shapes: lognormal sigma 1.0 and three trace interfaces.

| Setting | Refused at 70%, before | Refused at 70%, after overload | Useful work at 150%, share of capacity (s10 / snP / KLH / z23) | Mean |
|---|---|---|---|---|
| off | 0% | 0% | 47.5 / 50.8 / 55.1 / 46.9, 49-56% of calls time out | 50% |
| docs | 0.85-13.7% | 2.8-18.2% | 58.8 / 71.0 / 63.6 / 86.6 | 70% |
| rc200 | 0.05-3.0% | 0.03-5.5% | 83.2 / 80.0 / 62.9 / 90.0 | 79% |
| rc500 | 0.10-0.15% | 0.09-0.12% | 77.8 / 83.5 / 61.2 / 90.3 | 78% |
| buf50 | 0.03-6.4% | 0.02-3.7% | 78.2 / 76.5 / 65.4 / 90.5 | 78% |

- 500 samples removes almost all false refusals on all four shapes and still prevents every timeout under overload.
- It is NOT better everywhere: on KLH it does slightly less work under overload than docs (61.2 vs 63.6), within what one run could show by chance.
- Cost: median latency under overload is higher than docs (110 vs 60 ms on s10; 101 vs 73 on snP).
- What rc500 still refuses (about 0.1%) falls in or beside the measuring windows.
- NOT tested: low-traffic services, where 500 samples takes long to collect.

## 2. Repeats of the 8 affected interfaces (docs settings, 900 s counted, three NEW runs)
| Interface | First run | Repeats | Mean of repeats |
|---|---|---|---|
| snPEbQbBcv | 10.52 | 12.46, 13.00, 10.65 | 12.0% |
| XkZlXZsTX8 | 1.34 | 3.55, 6.04, 5.73 | 5.1% |
| KLH0K5XWXZ | 4.82 | 4.74, 4.67, 5.69 | 5.0% |
| KraG_YzyRm | 3.40 | 6.32, 2.62, 5.54 | 4.8% |
| FME9Tstnuy | 3.14 | 3.87, 5.71, 0.40 | 3.3% |
| z23nSeWGhG | 3.19 | 1.46, 2.75, 1.17 | 1.8% |
| O5munyZNVT | 2.50 | 1.38, 0.72, 1.27 | 1.1% |
| z83FDS020F | 1.86 | 1.90, 0.71, 0.04 | 0.9% |

Filter off: 0.00%. **5 of 8 are above 1% in every repeat; 7 of 8 on average; z83 is not.** Runs differ a lot, so quote ranges. The 11 others were run once only.

## 3. Refusals during Envoy's measuring windows (probe_split.py, 0.2 s logs)
Pooled over all repeats: 4.1% of refusals inside a window, 6.4% in a sample touching its edge, **89.5% outside**. Highest for KLH (25-34% inside or at the edge).

## 4. Formula for the bias, no fitted constants (formula.py, per_window.py)
Window opens at 0, arrivals at rate L, closes at T where L * int_0^T F = N. Share of samples at or below x: (int_0^x F + F(x)(T-x)) / int_0^T F.
- Against one reading per window: median error 4%, range -36% to +5% (34 arms). Counted over time instead: 11%, range -42% to +5%.
- The gap between the two: very low readings are replaced within seconds, high ones last about a minute. I did not confirm the mechanism in the source; Envoy's early re-measure at the minimum limit would do this.
- Envoy's cap of 50 running requests does NOT explain the gap (window_sim.py): first guess, wrong.
- Poor fit: O5munyZNVT (formula 79, Envoy 103-123).
- These comparisons were made AFTER seeing the data. Test on new conditions: `sweep_prediction.txt`, written before the sweep ran.

Update: the early re-measure IS in the source (gradient_controller.cc, v1.40.2): after 5 intervals in a row at the minimum limit, Envoy starts a new window at once.

## 5. Sweep: 3 interfaces x 50/100/200/500 samples x 30/50/70/90% load, 300 s each, one run
**Formula against saved predictions (sweep_check.txt): median error 4%, range -20% to +10%, 48 conditions.** Predictions were written before the run. Worst misses are at 90% load.

Refused, % (filter off: 0.00% everywhere):
| Interface | Samples | 30% | 50% | 70% | 90% |
|---|---|---|---|---|---|
| snP | 50 | 0.50 | 6.19 | 15.36 | 18.48 |
| snP | 100 | 0.08 | 0.89 | 9.83 | 8.74 |
| snP | 200 | 0.00 | 0.14 | 1.43 | 5.64 |
| snP | 500 | 0.00 | 0.00 | 0.16 | 1.32 |
| KraG | 50 | 0.44 | 1.12 | 3.64 | 7.78 |
| KraG | 100 | 0.02 | 0.35 | 3.05 | 10.28 |
| KraG | 200 | 0.00 | 0.19 | 0.13 | 6.46 |
| KraG | 500 | 0.00 | 0.01 | 0.19 | **12.77** |
| XkZ | 50 | 0.00 | 2.26 | 4.98 | 6.13 |
| XkZ | 100 | 0.00 | 0.00 | 3.25 | 0.11 |
| XkZ | 200 | 0.00 | 0.00 | 0.04 | 0.45 |
| XkZ | 500 | 0.00 | 0.00 | 0.15 | 0.30 |

**The 500-sample remedy is NOT safe at 90% load on KraG.** Baselines there are fine (67-77 ms, true 73). The limit collapses from 1000 to 25 in under a second, then Envoy re-measures at a limit of 25, and one window took 6 s with most requests refused. On KraG 0.5% of calls take about 9 s and use 47% of worker time, so slow calls hold the slots. More samples makes that window longer. At 90% load some real queueing exists (filter off: p99 1034 ms), so not every one of those refusals is plainly wrong.
Follow-up: floor_prediction.txt (minimum limit 50 instead of 25, three runs on KraG, one on snP).

## 6. Higher minimum limit (50 instead of 25): predictions held (floor_prediction.txt)
900 s at 90% load, then 210 s at 150%. KraG: three runs. snP: one run. Filter off: 0% refused at 90%; 48-55% of calls time out at 150%.

| Setting | KraG refused at 90% | snP refused at 90% | KraG useful work at 150% | snP useful work at 150% |
|---|---|---|---|---|
| docs (50 samples, min 25) | 9.2, 13.4, 11.3 | 19.6 | 75.7, 76.9, 74.6% | 70.2% |
| 500 samples, min 25 | 12.1, 10.2, 10.0 | 0.50 | 72.3, 74.6, 70.1% | 83.2% |
| 200 samples, min 50 | 2.4, 3.4, 2.2 | 1.67 | 93.2, 94.0, 91.7% | 90.8% |
| **500 samples, min 50** | **1.7, 1.6, 2.6** | **0.57** | **93.8, 93.5, 95.4%** | **94.6%** |

- Both predictions held: refusals fell by more than half in all three runs, and overload work rose rather than fell.
- On KraG the sample count alone did nothing at 90%; the minimum limit did. On snP the sample count did.
- **Limit of this result:** the server has 64 workers and a minimum of 50 sits just under that. On a smaller server a minimum of 50 would let a queue build and protect less. So the advice must be "set the minimum near, but below, what the service can run at once", not "use 50". NOT tested on other server sizes.
- **Minimum limit alone (50 samples, min 50):** KraG 4.6, 5.1, 4.5% refused at 90%, 88.1, 91.8, 91.7% useful work at 150%; snP 8.8, 10.9% and 83.7, 82.9%. So each change helps and neither is enough alone.

## 7. Server size: 16 and 128 workers, one run each, predictions in size_prediction.txt
From here the harness takes a worker count per arm (`harness-64` and `main-64.go.txt` are the versions used for sections 1-6).
fNN = minimum limit; mNN = running requests allowed while measuring (docs: f25 m50).

| Server, service | Setting | Refused 70% | Refused 90% | Useful work 150% | Median ms at 150% |
|---|---|---|---|---|---|
| 128, snP | docs | 26.3 | 30.7 | 62.9 | 73 |
| 128, snP | 500, f50 | 0.75 | 1.20 | 79.0 | 87 |
| 128, snP | 500, f102 | 0.81 | 1.10 | 95.0 | 90 |
| 128, snP | **500, f102 m102** | **0.03** | **0.84** | **91.7** | 73 |
| 128, KraG | docs | 5.4 | 8.8 | 61.1 | 45 |
| 128, KraG | 500, f50 | 2.5 | 9.0 | 76.0 | 57 |
| 128, KraG | 500, f102 | 2.3 | 3.3 | 92.8 | 55 |
| 128, KraG | **500, f102 m102** | **0.03** | **0.90** | **94.4** | 49 |
| 16, snP | docs | 0.00 | 1.07 | 99.8 | 174 |
| 16, snP | 500, f50 | 0.00 | 0.16 | 98.4 | 270 |
| 16, snP | 500, f12 | 0.00 | 0.33 | 92.3 | 141 |
| 16, snP | 500, f12 m12 | 1.22 | 2.78 | 91.3 | 119 |
| 16, KraG | docs | 0.88 | 4.13 | 104* | 130 |
| 16, KraG | 500, f50 | 0.26 | 5.27 | 93.1 | 266 |
| 16, KraG | 500, f12 | 0.59 | 8.68 | 93.9 | 89 |
| 16, KraG | 500, f12 m12 | 2.49 | 7.91 | 88.8 | 65 |

*Above 100% because a few 9-second calls make the true mean vary between runs. Filter off: 0% refused at 70% and 90% everywhere. On KraG with 16 workers at 90% a real queue exists (filter off: median 639 ms), so refusals there are not plainly wrong.

- Prediction 1 HELD: on 16 workers a minimum of 50 doubles or triples median latency under overload (270 vs 141, 266 vs 89 ms).
- Prediction 2 HELD: on 128 workers, KraG at 90%: 9.0% with f50, 3.3% with f102, 0.9% with f102 m102.
- Prediction 3 MIXED: docs settings get worse with size on snP (1.1, 18-20, 30.7% at 90% for 16, 64, 128 workers) but not steadily on KraG (4.1, 8-13, 8.8%).
- **What this means:** the documentation example is a problem for LARGE services. On 16 workers it is about as good as anything tested, and the changes do not clearly help. For 64+ workers: 500 samples, with both limits near 80% of what the service can run at once. That needs the operator to know that number, which partly defeats an adaptive limit; say so in the paper.

## 8. Response times in their original order, one run each, predictions in order_prediction.txt
Sections 1-7 replay the trace shuffled. Here the same times are replayed in the order they were recorded. 64 workers, 70% load, 930 s.

| Service | docs, original order | docs, shuffled (mean of 3) | 500, f51 m51, original order |
|---|---|---|---|
| snP | 11.09 | 12.0 | 0.08 |
| KLH | 5.70 | 5.0 | 0.12 |
| KraG | 5.36 | 4.8 | 0.07 |
| XkZ | 4.51 | 5.1 | 0.08 |
| z83 | 2.74 | 0.9 | 0.09 |
| FME | 1.60 | 3.3 | 0.10 |
| O5m | 1.34 | 1.1 | 0.08 |
| z23 | 0.54 | 1.8 | 0.08 |

% refused. Filter off: 0 refused, 0 timeouts and unchanged latency on all 8, so the order creates no real overload.

- Prediction 1 HELD: 7 of 8 above 1% (needed 5). Prediction 2 HELD: 8 of 8 at or below 0.12% (needed 6 at 0.5%).
- Limits: the order of response times is real, but arrivals are still generated at a steady average rate; the trace was sampled, so calls next to each other in the file need not have been next to each other in production. One run per cell.

## 9. Defaults proposed for Envoy Gateway and Istio, one run per cell, predictions in gw_prediction.txt
Envoy 1.40.2, 64 workers, 70% load (about 45 running at once, so never overloaded), original-order trace, 930 s, about 500,000 requests per cell. Wanted result: 0% refused.
gw = Envoy's defaults as proposed in Gateway PR 10413 (p50, 3 at a time, 50 samples), with a 60 s interval added by us: Envoy has no default for it. The other columns raise the minimum limit to 51, then min_concurrency to 51, then samples to 500.

| Service | Calculated (probe_cost.py) | gw | minimum 51 | + min_concurrency 51 | + 500 samples |
|---|---|---|---|---|---|
| qZB | 2.17 | 2.18 | 2.19 | 0.03 | 0.09 |
| VMy | 2.21 | 2.25 | 2.28 | 0.01 | 0.09 |
| z83 | 2.20 | 2.23 | 2.18 | 0.02 | 0.11 |
| XkZ | 2.26 | 2.31 | 2.29 | 0.02 | 0.08 |
| snP | 2.61 | 2.61 | 2.63 | 0.01 | 0.07 |
| KLH | 8.62 | 8.83 | 8.27 | 0.01 | 0.14 |
| KraG | 12.33 | 12.46 | 11.91 | 0.01 | 0.08 |

% refused. No timeouts.

- Prediction 1 FAILED as written: 2-5% on 5 of 7 (needed 6). The other two were worse, 8.8 and 12.5%.
- Prediction 2 FAILED as written: 1.5-3% on 5 of 7 (needed 6). Its reason held: raising only the minimum limit changes nothing (11.9 against 12.5% at most).
- Prediction 3 FAILED: expected the low-baseline error to return above 0.5% on at least 2 services; none passed 0.03%. The minimum of 51 sits above the 45 running, so it hides any low baseline.
- Prediction 4 HELD: at most 0.14% on all 7.
- Prediction 5 HELD: the calculation, saved before the results were read, is within 3% of the measured value on all 7 (allowed: a factor of 1.5). So nearly all refusals come from the measuring windows.
- Limits: calls here average about 80 ms. The cost grows with call time and shrinks with a longer interval, so a 5 ms service would lose far less. A service with 3 or fewer calls running loses nothing. 51 fits a 64-worker service only. These runs do not test overload with p50 settings.
- Retries (`../envoy-retry`): the filter answers before the router, so a retry policy on the same Envoy does not retry its refusals. 10 requests at once: 7 refused, 0 retries. Control: a backend answering 503 was retried 30 times for 10 requests. Prediction HELD. Envoy's docs recommend retries here; that only works from the client or a proxy in front.

## 10. How many requests the probe lets through (m), one run per cell, predictions in probe_prediction.txt
Docs example (p90, 50 samples, minimum limit 25) with only min_concurrency changed. 64 workers, 70% load, original order, 930 s. % refused; in brackets, the part calculated from the measuring windows alone.

| m | snP | KraG | VMy |
|---|---|---|---|
| 3 | 3.42 (2.61) | 14.24 (12.31) | 2.29 (2.21) |
| 6 | 5.31 (1.42) | 12.61 (10.49) | 1.14 (1.15) |
| 12 | 4.32 (0.70) | 8.33 (6.78) | 0.60 (0.57) |
| 25 | 11.25 (0.26) | 2.44 (1.17) | 0.50 (0.22) |
| 50 | 11.68 (0.02) | 8.13 (0.02) | 1.80 (0.02) |

- Prediction 1 FAILED: VMy was lowest at 25, not 50. VMy had been called unaffected by the docs example (0.67% in one run); here it lost 1.80%.
- Prediction 2 FAILED: no U shape on snP. It was lowest at m = 3 and rose, unevenly, to 11.7%. m = 50 was the highest, as predicted.
- Prediction 3 HELD: KraG 14.2% at m = 3, lowest at 25.
- Prediction 4 HELD: at m = 3 all three are at or above the calculated part.
- Reading: no tested m is good on all three services with 50 samples and p90. The best m differs: 3, 25, 25. One run each and docs-example runs vary a lot, so see the repeats in section 11.
- Found while preparing repeats: the arrival pattern is fixed by the position in the run (seed = slot + 1). Earlier "new runs" in section 2 therefore redrew response times but reused arrival patterns. The repeats here rotate positions.

## 11. Repeats with new arrival patterns, predictions in rep_prediction.txt (all 5 HELD)
Two more runs of section 10 (% refused, runs 1 / 2 / 3, then the mean):

| m | snP | KraG | VMy |
|---|---|---|---|
| 3 | 3.42 / 3.77 / 6.38, mean 4.5 | 14.24 / 12.54 / 13.10, mean 13.3 | 2.29 / 2.50 / 2.26, mean 2.4 |
| 6 | 5.31 / 2.88 / 2.11, mean 3.4 | 12.61 / 12.79 / 13.34, mean 12.9 | 1.14 / 1.89 / 1.15, mean 1.4 |
| 12 | 4.32 / 5.59 / 2.68, mean 4.2 | 8.33 / 8.05 / 7.51, mean 8.0 | 0.60 / 1.73 / 0.60, mean 1.0 |
| 25 | 11.25 / 14.86 / 11.14, mean 12.4 | 2.44 / 1.63 / 1.83, mean 2.0 | 0.50 / 1.79 / 1.01, mean 1.1 |
| 50 | 11.68 / 13.82 / 12.79, mean 12.8 | 8.13 / 6.31 / 3.48, mean 6.0 | 1.80 / 0.72 / 0.91, mean 1.1 |

- In no run was any m at or below 0.5% on all three services. m = 25 is the best for KraG (2.0%) and nearly the worst for snP (12.4%).
- KraG has a clear U shape in all three runs. snP is flat (about 3-5%) up to 12, then jumps to about 12%. VMy falls from 3 and is flat from 12.

One more run of section 9 (run 1 / run 2):

| Service | Calculated | gw | minimum 51 and min_concurrency 51 |
|---|---|---|---|
| qZB | 2.17 | 2.18 / 2.16 | 0.03 / 0.02 |
| VMy | 2.21 | 2.25 / 2.25 | 0.01 / 0.02 |
| z83 | 2.20 | 2.23 / 2.29 | 0.02 / 0.02 |
| XkZ | 2.26 | 2.31 / 2.32 | 0.02 / 0.02 |
| snP | 2.61 | 2.61 / 3.07 | 0.01 / 0.09 |
| KLH | 8.62 | 8.83 / 8.37 | 0.01 / 0.04 |
| KraG | 12.33 | 12.46 / 12.25 | 0.01 / 0.01 |

The calculation is within 5% of the measurement in 13 of 14 runs; snP run 2 was 18% above it.

## 12. Proposed defaults under overload and recovery, one run per cell, predictions in gwover_prediction.txt (all 5 HELD)
70% load for 330 s, 150% for 210 s, 70% for 360 s; first 30 s of each dropped. Each cell: refused at 70% before / after the overload; useful work at 150% as a share of capacity.

| Setting | snP | KraG | VMy |
|---|---|---|---|
| filter off | 0 / 0%; 40.2% | 0 / 0%; 51.2% | 0 / 0%; 51.9% |
| gw (proposed defaults) | 2.77 / 2.77%; 91.4% | 12.02 / 12.69%; 70.4% | 2.48 / 2.37%; 93.1% |
| minimum 51 | 2.53 / 2.29%; 93.7% | 12.25 / 12.66%; 88.0% | 2.54 / 2.26%; 94.4% |
| + min_concurrency 51 | 0.06 / 0.01%; 95.1% | 0.00 / 0.00%; 95.1% | 0.03 / 0.02%; 97.1% |
| + 500 samples | 0.07 / 0.11%; 95.5% | 0.14 / 0.11%; 94.5% | 0.12 / 0.09%; 96.8% |

- Filter off: 52-58% of calls time out at 150%. With the filter, in any setting: none.
- Raising both values gives fewer false refusals and no less protection on all three. Median latency at 150% was not higher than with the defaults (71/86, 42/43, 86/94 ms).
- With p50, 500 samples add nothing over 50 once both values are raised. The 500-sample advice in earlier sections is for p90.
- Prediction 4's reason (repeated measurements when the minimum is above min_concurrency) was NOT seen: 2-3 measurements started under overload with either setting. The gap is the cost of each measurement.
- Limits: one run each, 64 workers; 51 was chosen knowing the server size.

## 13. Repeat of section 12 with new arrival patterns: all 5 predictions HELD again
Run 1 / run 2. Highest refusal at 70% load (before or after), then useful work at 150%.

| Setting | snP | KraG | VMy |
|---|---|---|---|
| gw (proposed defaults) | 2.77 / 3.03%; 91.4 / 90.8% | 12.69 / 13.39%; 70.4 / 62.2% | 2.48 / 2.36%; 93.1 / 93.8% |
| minimum 51 | 2.53 / 2.76%; 93.7 / 92.8% | 12.66 / 13.53%; 88.0 / 87.5% | 2.54 / 2.39%; 94.4 / 92.4% |
| + min_concurrency 51 | 0.06 / 0.12%; 95.1 / 96.0% | 0.00 / 0.02%; 95.1 / 95.0% | 0.03 / 0.02%; 97.1 / 96.7% |
| + 500 samples | 0.11 / 0.09%; 95.5 / 96.0% | 0.14 / 0.14%; 94.5 / 94.6% | 0.12 / 0.10%; 96.8 / 96.5% |

Filter off: 49-58% of calls time out at 150% in the two runs. The posted Gateway comment used run 1 only and says "over half"; over both runs it is "about half" (lowest 48.9%), and the defaults' useful work is 62-94%, not 70-93%. Use these numbers in any reply.
