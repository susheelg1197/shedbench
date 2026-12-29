# The paper's single runs on two other machines: results

Seven of the eight predictions held on both machines, one failed on both ([PREDICTIONS-single-runs.md](../PREDICTIONS-single-runs.md), written first).

**What failed (W2).** The adaptive setting was sized for 64 workers and the server had 128. On service A it refused 3.0% (x86) and 3.2% (ARM) in the first period at 70% load, not at most 1.5%; on the first machine it was 0.4%. In the second period at 70% load, after the higher loads, it was 0.15% and 1.9% (first machine 0.13%). So this figure varies from run to run by a few points. It is still far from the 16 to 45% that a fixed limit of the wrong size refuses, and useful work at 150% load was 91 to 99% on all three services.

**What held.** Every fixed limit was within 1 point of the published value; on a server of half the size no setting refused more than 0.13%; Envoy's defaults refused what the calculation says on all seven services, within 13%; raising only the minimum limit changed nothing; raising both limits brought it to at most 0.15%.

```
ubuntu-24.04: 52 of 52 settings; worst lag 11 ms; void []
  W1 held   new, published: {'Kra128_fix51': (44.93, 45.19), 'Kra128_fix64': (31.14, 31.55), 'Kra128_fix80': (16.0, 16.42), 'VMy128_fix51': (45.02, 45.58), 'VMy128_fix64': (31.68, 32.41), 'VMy128_fix80': (16.46, 17.33), 'snP128_fix51': (44.95, 45.3), 'snP128_fix64': (31.58, 31.95), 'snP128_fix80': (15.97, 16.41)}
  W2 FAILED {'snP128_adapt51': (2.99, 97.0), 'Kra128_adapt51': (0.47, 92.2), 'VMy128_adapt51': (0.15, 98.6)}
  W3 held   largest 0.09
  W4 held   smallest 98.8
  G1 held   new, calculated, published: {'qZB': (2.19, 2.17, 2.18), 'VMy': (2.26, 2.21, 2.25), 'z83': (2.18, 2.2, 2.23), 'XkZ': (2.34, 2.26, 2.31), 'snP': (2.66, 2.61, 2.61), 'KLH': (8.48, 8.62, 8.83), 'Kra': (12.61, 12.33, 12.46)}
  G2 held   new, calculated, published: {'qZB': (2.23, 2.17, 2.19), 'VMy': (2.2, 2.21, 2.28), 'z83': (2.23, 2.2, 2.18), 'XkZ': (2.14, 2.26, 2.29), 'snP': (3.13, 2.61, 2.63), 'KLH': (9.39, 8.62, 8.27), 'Kra': (11.67, 12.33, 11.91)}
  G3 held   {'qZB': 0.02, 'VMy': 0.02, 'z83': 0.02, 'XkZ': 0.01, 'snP': 0.05, 'KLH': 0.03, 'Kra': 0.01}
  V  held   {'wrong0': 6, 'wrong1': 5, 'wrong2': 5, 'wrong3': 4, 'wrong4': 11, 'wrong5': 3, 'gw0': 3, 'gw1': 4, 'gw2': 4, 'gw3': 5, 'gw4': 3, 'gw5': 7}

ubuntu-24.04-arm: 52 of 52 settings; worst lag 7 ms; void []
  W1 held   new, published: {'Kra128_fix51': (44.91, 45.19), 'Kra128_fix64': (31.21, 31.55), 'Kra128_fix80': (16.08, 16.42), 'VMy128_fix51': (45.0, 45.58), 'VMy128_fix64': (31.66, 32.41), 'VMy128_fix80': (16.46, 17.33), 'snP128_fix51': (44.99, 45.3), 'snP128_fix64': (31.62, 31.95), 'snP128_fix80': (15.96, 16.41)}
  W2 FAILED {'snP128_adapt51': (3.17, 97.5), 'Kra128_adapt51': (0.47, 90.9), 'VMy128_adapt51': (0.15, 98.4)}
  W3 held   largest 0.13
  W4 held   smallest 98.9
  G1 held   new, calculated, published: {'qZB': (2.18, 2.17, 2.18), 'VMy': (2.17, 2.21, 2.25), 'z83': (2.21, 2.2, 2.23), 'XkZ': (2.2, 2.26, 2.31), 'snP': (2.94, 2.61, 2.61), 'KLH': (8.66, 8.62, 8.83), 'Kra': (13.04, 12.33, 12.46)}
  G2 held   new, calculated, published: {'qZB': (2.19, 2.17, 2.19), 'VMy': (2.21, 2.21, 2.28), 'z83': (2.24, 2.2, 2.18), 'XkZ': (2.3, 2.26, 2.29), 'snP': (2.49, 2.61, 2.63), 'KLH': (8.46, 8.62, 8.27), 'Kra': (12.04, 12.33, 11.91)}
  G3 held   {'qZB': 0.02, 'VMy': 0.02, 'z83': 0.02, 'XkZ': 0.02, 'snP': 0.15, 'KLH': 0.02, 'Kra': 0.01}
  V  held   {'wrong0': 7, 'wrong1': 6, 'wrong2': 6, 'wrong3': 2, 'wrong4': 2, 'wrong5': 2, 'gw0': 3, 'gw1': 7, 'gw2': 3, 'gw3': 4, 'gw4': 2, 'gw5': 6}
```

Raw output is in `raw/`; `python3 ../judge_single.py raw` repeats the check.
