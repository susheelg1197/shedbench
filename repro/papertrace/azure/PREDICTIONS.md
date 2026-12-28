# Does the spread of the window minimum tell who suffers? A test on a second trace
Written December 28, 2026, 18:44 (US Eastern), before any of these simulations. The statistics in [cmin.txt](cmin.txt) had been computed; no limiter had been run on this data.

**Why.** On 19 interfaces of Alibaba's trace, a Gradient2 limiter fed the window minimum rejected healthy traffic on seven. Afterwards it was noticed that those seven had a coefficient of variation of the window minimum between 0.17 and 0.65, and the other 12 between 0.01 and 0.15. That was seen after the fact, on a small sample. Here it is tested on data that had no part in it.

**What runs.** The simulation of `../main.go`, unchanged except for the input: durations from Microsoft's [Azure Functions Invocation Trace 2021](https://github.com/Azure/AzurePublicDataset/blob/master/AzureFunctionsInvocationTrace2021.md) (CC-BY; Zhang et al., SOSP 2021), all ten functions that pass the same selection rule ([select_azure.py](../../envoy/second-trace/select_azure.py)). Independent draws, 70% load, tolerance 1 unless stated, ten seeds. "Rejects" means at least 0.1% on average.

| | Prediction | Confidence |
|---|---|---|
| T1 | minimum-fed: rejects on exactly the four functions at 0.17 or above (556ccf 0.80, 9b61fd 0.18, 653cdb 1.08, 30aa43 0.47) and on none of the six at 0.15 or below | 55% |
| T2 | the same, with at most one function on the wrong side | 82% |
| T3 | mean-fed: rejects on at least two of the four functions whose window mean varies most (cc5bb2 0.26, 34f477 0.23, 30aa43 0.22, 6b2db9 0.20) | 62% |
| T4 | mean-fed with tolerance 1.5: rejects on none | 78% |
| T5 | minimum-fed without the readings below the 0.1st percentile: rejects on none | 55% |

If T2 fails, the paper's remark about the window minimum is withdrawn.
