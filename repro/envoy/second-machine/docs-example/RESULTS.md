# The documentation example with one number changed: results

Predictions were public before the runs ([PREDICTIONS.md](PREDICTIONS.md)). Requests refused, %, at 70% load; one run per cell, load generator at most 7 ms late. Services are named by the first letters of their id in the trace.

| Service | x86, 50 samples | x86, 500 | ARM, 50 samples | ARM, 500 |
|---|---|---|---|---|
| snP | 13.77 | 0.13 | 12.78 | 0.08 |
| Kra | 7.79 | 0.09 | 8.67 | 0.08 |
| z23 | 5.35 | 0.10 | 1.33 | 0.11 |
| KLH | 3.41 | 0.19 | 3.87 | 0.17 |
| XkZ | 2.82 | 0.09 | 5.58 | 0.11 |
| O5m | 2.31 | 0.12 | 1.67 | 0.10 |
| FME | 0.66 | 0.14 | 3.27 | 0.12 |
| z83 | 0.55 | 0.10 | 2.55 | 0.10 |
| **mean** | 4.58 | 0.12 | 4.96 | 0.11 |

## The judge's output

```
ubuntu-24.04: 16 of 16, worst lag 5 ms
  snP: 50 samples 13.77   500 samples 0.13
  Kra: 50 samples  7.79   500 samples 0.09
  z23: 50 samples  5.35   500 samples 0.10
  KLH: 50 samples  3.41   500 samples 0.19
  XkZ: 50 samples  2.82   500 samples 0.09
  O5m: 50 samples  2.31   500 samples 0.12
  FME: 50 samples  0.66   500 samples 0.14
  z83: 50 samples  0.55   500 samples 0.10
  D1 held 0.19
  D2 held 4.58
  D3 held 0.12
  D4 held 5

ubuntu-24.04-arm: 16 of 16, worst lag 7 ms
  snP: 50 samples 12.78   500 samples 0.08
  Kra: 50 samples  8.67   500 samples 0.08
  XkZ: 50 samples  5.58   500 samples 0.11
  KLH: 50 samples  3.87   500 samples 0.17
  FME: 50 samples  3.27   500 samples 0.12
  z83: 50 samples  2.55   500 samples 0.10
  O5m: 50 samples  1.67   500 samples 0.10
  z23: 50 samples  1.33   500 samples 0.11
  D1 held 0.17
  D2 held 4.96
  D3 held 0.109
  D4 held 7
```

At 90% load, 500 samples alone did not help one service with rare, very slow calls (12.8 and 14.5% refused, measured on the first machine). Raw output is in `raw/`; `python3 judge.py raw` repeats the check.
