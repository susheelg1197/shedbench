# Envoy's new probe-free controller in a real Envoy: predictions
Written December 28, 2026, 17:37 (US Eastern), before any run.

**Why.** Envoy merged a controller without probes on December 28, 2026 (pull request 47989, commit a22126fd7b). Section 9 of the paper describes it from simulations only and says so: "We have not run either controller in Envoy ourselves." The simulations drove the same source file against a simulated upstream (`../../../envoy-check/realcc`). These runs repeat the paper's cases in Envoy itself, built by the project: image `envoyproxy/envoy:dev-8e992fc377ee...`, six commits after the merge.

**Setup.** `ewma_controller_config: {}` (all defaults), test server with 64 workers and a mean of 80 ms, two Envoy workers. `gradient` is the older controller with the settings the paper recommends. Machines: GitHub's free 4-core Linux runners, x86 and ARM, one run of each group on each. `gen.py` writes the settings, `judge.py` judges.

| Group | What happens |
|---|---|
| healthy0, healthy1 | eight services from the trace at 70% load; 3 minutes to start, then 12.5 minutes counted |
| step | 35% load; after 600 s every response takes 2.5 times as long (capacity is still enough) |
| over | 50% load for 5 minutes, then twice the capacity for two hours |
| slow | mean response time 1 s, 70% load, 25 minutes |

A group whose load generator was ever more than 300 ms late is void and is run once more; both runs are kept.

| | Prediction, on each machine | Simulation said | Confidence |
|---|---|---|---|
| P1 | healthy: at most 0.1% refused for all eight services | 0.00% (earlier version) | 85% |
| P2 | step: 80 to 92% refused in the 300 s after the change, both runs with constant times | 87-88% | 85% |
| P3 | step: the last 10 s with at least 1% refused ends 400 to 520 s after the change, both runs | 450-460 s | 75% |
| P4 | step: 80 to 92% also with recorded response times | 87-88% | 78% |
| P5 | step: the older controller refuses at most 5% in the same 300 s, because its next probe learns the new latency | not simulated | 72% |
| P6 | over: the limit stands at 1000 at the end, both runs | 1000 | 78% |
| P7 | over: admitted requests take a median of 1.0 to 1.5 s in the last 10 minutes, both runs | 1.25 s | 75% |
| P8 | over: the older controller's limit never passes 150 and its median stays at or under 250 ms | not simulated | 75% |
| P9 | slow: at most 1% refused in the last 15 minutes, all three runs, so the start at a limit of 3 is overcome | leaves 3 (another contributor's test) | 70% |

If P2, P3, P6 or P7 fails, the paper's Section 9 must be corrected, whichever way it goes. If P1 holds and P5 fails, the new controller looks better than the paper says.
