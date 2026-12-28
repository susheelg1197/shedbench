# A second company's response times: predictions
Written December 28, 2026, 18:32 (US Eastern), before any of these runs. The rule that chose the functions was [public first](select_azure.py) (d821d72).

**Why.** Every measured result of the paper uses one trace, Alibaba's. Here the same filter gets durations from Microsoft's [Azure Functions Invocation Trace 2021](https://github.com/Azure/AzurePublicDataset/blob/master/AzureFunctionsInvocationTrace2021.md) (CC-BY; Zhang et al., SOSP 2021): two weeks, 1.98 million calls. Ten of 424 functions pass the paper's rule; the first eight by name are used (`selection.txt`). They are far more uneven than Alibaba's services: standard deviation 0.8 to 6.2 times the mean.

**What runs.** As in the paper: Envoy 1.40.2, 64 workers, 70% load, 15.5 minutes, durations scaled to a mean of 80 ms and replayed in recorded order, generated arrivals. Settings: `docs` (the documentation's example), `n500` (only `request_count` 500), `rec` (500 and both limits 51), `def` (Envoy's defaults), `off`. GitHub's x86 and ARM machines, one run each. A group whose load generator was ever more than 300 ms late is void. `calculated.txt` holds what the paper's two calculations say, made from the durations alone.

| | Prediction, on each machine | Confidence |
|---|---|---|
| A1 | `def`: refused within 25% of the calculated value (2.3 to 11.7%) for at least 7 of 8 functions | 72% |
| A2 | `docs`: more than 1% refused for at least 5 of 8, and at least 2% on average | 78% |
| A3 | `docs`: the lower the calculated reading is against the true 90th percentile, the more is refused: rank correlation of -0.5 or below | 62% |
| A4 | `n500`: at most 1% refused for at least 6 of 8, but more than 1% for F7, whose reading stays at a third of the true value | 58% |
| A5 | `rec`: at most 0.5% refused for at least 7 of 8 | 72% |
| A6 | `off`: 0.00% for all | 95% |
| A7 | no group is void | 92% |

If A1 or A2 fails, the paper's losses are tied to Alibaba's trace more closely than it says, and the paper has to say so.
