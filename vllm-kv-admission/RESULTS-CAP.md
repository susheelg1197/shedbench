# Tuned request limit against a watermark: 286 runs, 2026-12-26 19:26
Full tables: cap_table.md. Time model: steps + r x computed tokens, r assumed (0.003, 0.01, 0.03), not measured on a GPU.

| Prediction | Stated | Result |
|---|---|---|
| C1 tuned limit within 3% of the best on its own workload (r = 0.01) | 75% | **Missed**: 4.4% behind, because the watermark was better even there |
| C2 its regret is above 10% on another workload | 80% | Held: 31.9% (short), 18.0% (heavy) |
| C3 watermark 0.05 within 8% on all four | 70% | Held: 0.5% at worst |
| C4 on equal lengths a limit beats watermark 0.05 by over 5% | 70% | **Missed**: the best limit was 6.2% slower |
| C5 watermark's worst regret is lower at all three r | 75% | Held: 1.5 / 0.5 / 0.1% against 35.6 / 31.9 / 12.6% |

Even the best fixed limit chosen with hindsight was up to 3.9 / 12.8 / 11.1% behind the best rule.

**Correction, December 28, 2026.** Tuning window 5 shares 505 of 512 requests with test window 0, so tuning and test data were not fully separate. Tuning without it, and scoring without any overlapping window, picks the same limits and gives the same worst cases to within 0.1 points (overlap_check.py).
