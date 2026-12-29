# The last two services: results

**In short.** With the paper's settings (500 samples, both limits 51, 90th percentile), F and G lost at most 0.11% at 70% load and did at least 97.0% useful work at 150%. The settings have now been tried on all 19 services of the paper; none lost more than 0.17% at 70% load.

All four predictions, written first ([PREDICTIONS.md](PREDICTIONS.md)), held on both machines, three runs each.

```

ubuntu-24.04, three runs, worst lag 8 ms
  F_rec  refused at 70%: [0.08, 0.09, 0.07]   useful work at 150%: [97.7, 98.1, 98.3]
  G_rec  refused at 70%: [0.09, 0.08, 0.11]   useful work at 150%: [97.0, 97.6, 97.2]
  F_med  refused at 70%: [0.08, 0.07, 0.1]   useful work at 150%: [96.9, 96.9, 97.4]
  G_med  refused at 70%: [0.1, 0.09, 0.12]   useful work at 150%: [96.7, 96.7, 96.8]
  G1 held   0.11
  G2 held   97.0
  G3 held   0.12
  G4 held   8

ubuntu-24.04-arm, three runs, worst lag 8 ms
  F_rec  refused at 70%: [0.07, 0.1, 0.08]   useful work at 150%: [98.3, 97.5, 98.4]
  G_rec  refused at 70%: [0.08, 0.09, 0.08]   useful work at 150%: [97.5, 97.7, 97.4]
  F_med  refused at 70%: [0.08, 0.08, 0.09]   useful work at 150%: [96.8, 96.9, 97.0]
  G_med  refused at 70%: [0.1, 0.08, 0.09]   useful work at 150%: [96.7, 96.9, 96.6]
  G1 held   0.1
  G2 held   97.4
  G3 held   0.1
  G4 held   8
```

64 workers and response times scaled to a mean of 80 ms, as everywhere here. All 19 services come from one company; on [Microsoft's functions](../../../second-trace/RESULTS.md) the same settings lost 1.1 to 2.5% on two of eight. Raw output is in `raw/`; `python3 judge.py raw` repeats the check.
