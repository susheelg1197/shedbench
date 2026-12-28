# The cloud provider's settings and a cold start, on two other machines: results

All ten predictions held on x86 and on ARM ([PREDICTIONS.md](PREDICTIONS.md), written first). Requests refused, %, at 70% load, after the first 5.5 minutes; server with 500 workers. The Mac's void run is left out.

| Service and settings | Mac | x86 | ARM |
|---|---|---|---|
| H, the guide's example | 84.3, 64.4 | 78.2 | 84.3 |
| C, the guide's example | 8.9 | 9.5 | 9.5 |
| B, the guide's example | 6.7 | 6.8 | 6.7 |
| A, the guide's example | 0.7, 0.8 | 0.7 | 0.7 |
| D, the guide's example | 0.5 | 0.5 | 0.5 |
| H, 500 samples only | 1.4 | 1.6 | 1.4 |
| H, B, C, `min_concurrency` 400 and 2,000 samples | 0.0 | at most 0.01 | 0.0 |

At 150% load the changed settings did 98.3 and 98.2% useful work on B, with no timeouts (Mac: 98.1%).

**Cold start of Envoy's new controller,** 70% load from the first second: with the defaults 86 to 87% was refused in the first 30 s; with `initial_concurrency: 64` at most 0.11%.

These are the guide's settings on plain Envoy, not a test of the provider's product.

## The judge's output

```
ubuntu-24.04: worst lag ms {'ali0': 33, 'ali1': 13, 'ali2': 12, 'ali3': 11, 'ali4': 7, 'start': 3}; void []
  counted period, % refused: {'FME500_ali': 78.22, 'Kra500_ali': 9.46, 'KLH500_ali': 6.76, 'snP500_ali': 0.65, 'XkZ500_ali': 0.45, 'FME500_n500': 1.55, 'FME500_fix': 0.01, 'Kra500_fix': 0.0, 'KLH500_fix': 0.0}
  C1 held   [78.22]
  C2 held   [9.46]
  C3 held   [6.76]
  C4 held   [0.65, 0.45]
  C5 held   [0.01, 0.0, 0.0]
  C6 held   (1.5, 34.44, 0.0, 98.3)
  C7 held   {'ali0': 33, 'ali1': 13, 'ali2': 12, 'ali3': 11, 'ali4': 7, 'start': 3}
  start, % refused in 0-30 s, 0-120 s, 180-480 s: {'b_def': [87.36, 37.2, 0.0], 'b_deftrace': [85.96, 36.22, 0.0], 'b_i64': [0.1, 0.02, 0.0], 'b_i64trace': [0.0, 0.0, 0.0]}
  S1 held   
  S2 held   
  S3 held   

ubuntu-24.04-arm: worst lag ms {'ali0': 6, 'ali1': 10, 'ali2': 9, 'ali3': 8, 'ali4': 6, 'start': 3}; void []
  counted period, % refused: {'FME500_ali': 84.29, 'Kra500_ali': 9.48, 'KLH500_ali': 6.74, 'snP500_ali': 0.67, 'XkZ500_ali': 0.47, 'FME500_n500': 1.37, 'FME500_fix': 0.0, 'Kra500_fix': 0.0, 'KLH500_fix': 0.0}
  C1 held   [84.29]
  C2 held   [9.48]
  C3 held   [6.74]
  C4 held   [0.67, 0.47]
  C5 held   [0.0, 0.0, 0.0]
  C6 held   (1.5, 34.51, 0.0, 98.2)
  C7 held   {'ali0': 6, 'ali1': 10, 'ali2': 9, 'ali3': 8, 'ali4': 6, 'start': 3}
  start, % refused in 0-30 s, 0-120 s, 180-480 s: {'b_def': [87.35, 37.21, 0.0], 'b_deftrace': [87.38, 36.46, 0.0], 'b_i64': [0.11, 0.03, 0.0], 'b_i64trace': [0.02, 0.01, 0.0]}
  S1 held   
  S2 held   
  S3 held
```

Raw output is in `raw/`; `python3 judge.py raw` repeats the check.
