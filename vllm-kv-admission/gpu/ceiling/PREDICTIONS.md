# What is the most any admission rule could gain, prefix caching on?
Written 2026-12-28 15:50, before ceiling.py was run once.

| | Prediction | Probability |
|---|---|---|
| U1 | Chat bursts: no rule can beat the 5% watermark by more than 10% in modelled T4 seconds (mean of 3) | 65% |
| U2 | Long-answer bursts: the same | 45% |
| U3 | At least half of what is left comes from the end of the burst, when nothing waits | 60% |

**Use.** If the ceiling over 5% is under 10%, a cleverer rule for starting requests is not worth a research project for bursts like these, and the article and the vLLM proposal can say so. If it is above 15%, find out where the rest goes before any new idea.

Added 15:51, after ceiling.py (U1 held at 7.6%, U2 failed at 14.1%) and before order.py was run:

| | Prediction | Probability |
|---|---|---|
| U4 | Long answers, 5% watermark: longest answer first gains at least half of what is left (7% or more over arrival order, mean of 3) | 65% |
| U5 | Chat: longest first gains under 5% over arrival order | 65% |

Longest first needs to know the lengths, so it is a reference point and not a rule to use.
