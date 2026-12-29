# Code completion near capacity: predictions
Written December 28, 2026, 20:57 (US Eastern), before any run with a watermark on this load.

**Why.** A default would also apply to code completion: long prompts, answers of about 28 tokens, hardly ever stopped. A watermark has little to save there, so it can only cost. We had replayed only queues that arrive all at once, never steady arrivals.

**Known before the start.** The queues of 512: at 2% up to 13 more steps, always under 1%. The default alone at about twice its capacity (five sets) served 60 to 90 output tokens per second, mean 70.5, with 1 to 3 stops in 75 s. Capacity is set to 70 (code_capacity.json); it differs from set to set, so "1.0" is an average.

**What runs.** As in [PREDICTIONS.md](PREDICTIONS.md): vLLM's scheduler, prefix caching on, the T4's modelled clock (up to 10% too fast near capacity on chat, not checked on code). 11 separate sets of 600 consecutive requests from the 2023 Azure code trace, prompts up to 3,000 tokens; random arrivals at 0.85, 1.0, 1.1 and 1.3; default, 2% and 5%. 132 runs.

| | Prediction | Confidence |
|---|---|---|
| D1 | At 0.85, 2% changes the served tokens by at most 0.3% on average | 90% |
| D2 | At 0.85 and 1.0, 2% makes the mean first token at most 3% later | 78% |
| D3 | At 1.1 and 1.3, 2% does not serve more than 0.5% fewer tokens on average | 80% |
| D4 | At 1.3, 5% does not serve more than 1% fewer tokens on average | 78% |
| D5 | At 1.3, 2% makes the mean first token at most 2% later | 75% |

If any fails, the cost goes into the proposal to vLLM beside the gains.
