# The last two services: predictions
Written December 28, 2026, 20:29 (US Eastern), before any of these runs.

**Why.** The paper's settings (500 samples, minimum limit and probe limit 51, 90th percentile) were tried on 17 of its 19 services. F and G are missing. A sentence about all 19 needs all 19.

**What runs.** The same as for [the twelve](../PREDICTIONS.md): Envoy 1.40.2, 64 workers, 13 minutes at 70% load (the first 3 not counted), 5 minutes at 150%. x86 and ARM, three runs each. `rec`: the paper's settings. `med`: the same with the median. [calculated.txt](calculated.txt): baselines are 1.1 to 1.3 times the true value for both.

| | Prediction, on each machine | Confidence |
|---|---|---|
| G1 | `rec` at 70%: at most 0.5% refused, both services, every run | 93% |
| G2 | `rec` at 150%: at least 95% useful work, both services, every run | 75% |
| G3 | `med` at 70%: at most 0.5% refused, both services, every run | 85% |
| G4 | load generator never more than 300 ms late | 92% |

If G1 fails, the paper says on which service its advice fails.
