# Azure trace round: 300 runs, 2026-12-26 19:02
vLLM's real scheduler on Azure's public 2023 traces (conversation and code), 5 windows of 512 consecutive requests each. Full table: trace_table.md.

| Prediction | Stated | Result |
|---|---|---|
| T1 conversation, burst: default recomputes 5-30% | 65% | Held: 16.9% |
| T2 conversation: watermark 0.05 removes 80%+ of it for at most 6% | 70% | Held: 99%+ removed for 3.3-4.0% |
| T3 conversation, cap 1,000: full reservation loses at least 25% | 75% | Held: 39.9% in a burst, 37.7% with the trace's own arrivals |
| T4 conversation, exact cap: loses less than 15% | 65% | Held: 11.9% and 10.3% |
| T5 code: default recomputes under 3% | 75% | Held: about 1% |
| T6 code, cap 4,096: full loses at least 40% in a burst | 70% | Held: 54.4% |
| T7 order at cap 1,000 | 65% | Held in all four cases |

Against our own advice: on the code trace there is almost nothing to save, so a 5% watermark costs 2.5-3.8% for no real gain. There 2% is enough (1.1-1.5%), and with an exact cap even full reservation costs less (1.4-2.1%) than the 5% watermark.
With real lengths the penalty of an exact-cap reservation (10-12%) is much smaller than with the heavy synthetic mix (27-33%). The paper must say this.
Limits: steps, not seconds; one pool size; arrival times rescaled to load 1.1; traces from 2023, with short answers by today's standards.
Data: Azure Public Dataset (AzureLLMInferenceDataset2023, from the Splitwise paper, ISCA 2024). The files are not copied here; trace_round.py expects them in traces/.

**Correction, December 28, 2026.** The windows are not all independent: window starts were drawn without a check for overlap. Conversation windows 1 and 2 share 320 of 512 requests, code windows 0 and 3 share 488. Leaving out either one of a pair changes no mean in trace_table.md by more than 1.2 percentage points.
