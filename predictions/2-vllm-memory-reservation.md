# Second round, written 2026-12-26 15:23 before any run
New cells: pool sizes half and double the first round; steady load 0.7 and 1.1 (first round: 0.9). Same rules, caps, mixes, 5 seeds.
- Q1: watermark 0.05 cuts recomputed tokens by at least 80% (cell mean) at both new pool sizes. 70%
- Q2: its cost in tokens per step is larger at the half pool than at the double pool, and at most 8% anywhere. 65%
- Q3: full reservation at an exact cap loses at least 15% tokens per step on the heavy mix at all pool sizes. 75%
- Q4: that loss is smaller with the double pool than with the half pool. 60%
- Q5: at load 0.7, every rule is within 3% of the default in tokens per step, except full at 16x. 65%
- Q6: at load 1.1, the order of the rules at 4x cap is default or watermarks first, fraction next, full last. 75%
- Q7: a watermark of 0.05 leaves over 10% recomputation in at least one half-pool cell. 35%
Kill for the paper: Q1 and Q3 both fail.
