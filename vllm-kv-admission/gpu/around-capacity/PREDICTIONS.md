# What does a small watermark cost when the server is not overloaded? Predictions
Written December 28, 2026, 20:19 (US Eastern), before these runs.

**Why.** A default applies to every server, also to those with no shortage. All our timed gains come from overload. Below capacity we timed only a 5% watermark, only on chat, only with prefix caching off. A watermark can only cost something where it holds a request back, so the dangerous zone is around capacity: memory is nearly full now and then, and the first token waits.

**Known before the start.** A first replay with three sets per workload, a CPU server's clock and caching on: at 0.85 of capacity 5 of 6 sets had no stops, and all settings gave the same schedule there. At 1.0 the served tokens differed by at most 0.9%, and the mean first token by up to +3% at 2% and +13% at 5%. The capacity here is the one estimated with caching off; with caching on the default carries more.

**What runs.** vLLM's scheduler at the commit of the other replays (9766401f19), prefix caching on, with the clock fitted to a T4 (error up to 8% on bursts, caching off). No model and no GPU: decisions are the scheduler's, seconds are modelled. 40 sets per workload: chat, 400 consecutive requests each from the 2023 Azure trace without overlap; long answers, generated. Random arrivals at 0.85, 1.0, 1.1 and 1.2 times capacity. Default, 2% and 5%. 960 runs.

| | Prediction | Confidence |
|---|---|---|
| N1 | At 0.85, 2% changes the served tokens by at most 0.3% on average, both workloads | 92% |
| N2 | At 0.85, 2% makes the mean first token at most 3% later, both workloads | 75% |
| N3 | At 1.0 and 1.1, 2% does not serve more than 0.3% fewer tokens on average, both workloads | 82% |
| N4 | At 1.0, 2% makes the mean first token at most 5% later, both workloads | 60% |
| N5 | At 1.2, 2% serves more tokens, 95% interval above zero, both workloads | 62% |
| N6 | At 1.0, 5% delays the mean first token more than 2% does, both workloads | 72% |

**Consequences.** If N1, N2, N3 or N4 fails, the cost goes into the proposal to vLLM and into the article, beside the gains. If N3 fails clearly, no default is proposed.

**Changed December 28, 2026, 20:23, before any result was seen.** The first start stopped with an error and wrote no results: four of the 40 chat sets had too few answer tokens for the highest load. Now 36 sets per workload, chat sets of 487 consecutive requests, 864 runs. No prediction or confidence was changed.
