# Envoy's defaults on the twelve untested services: results

**In short.** On two of the twelve services the defaults refuse 8 to 16% of healthy requests, not the 2.2% that the paper's calculation gives. Which two was predicted before the runs, from their response times alone. On the other ten the calculation is right within 5%.

Predictions were written first ([PREDICTIONS.md](PREDICTIONS.md)). T1, T2 and T4 held on both machines. **T3 failed on both:** with both limits at 51, T01 still loses 1.3% on x86 and 0.9% on ARM, not at most 0.5%.

| | Share (median baseline with its 25% buffer / true median) | Calculated, % | Defaults refuse, %, x86 / ARM | Both limits 51, % |
|---|---|---|---|---|
| T01 | 0.77 | 2.2 | 8.4 / 13.6 | 1.28 / 0.92 |
| T10 | 0.77 | 2.2 | 16.3 / 15.0 | 0.17 / 0.15 |
| other ten | 1.10 to 1.26 | 2.2 to 2.4 | 2.1 to 2.4 | at most 0.03 |

**Why.** The defaults lose requests in two ways. While Envoy measures, it lets only 3 requests run; that loss is what the paper calculates. On T01 and T10 some baselines are also too low, so healthy traffic looks slow and the limit stays low between measurements. In the logs, 73 to 83% of the refusals on these two services fell between measurements, and 99% of those in periods whose baseline, buffer included, was below the true median ([refusal_split.txt](refusal_split.txt), from `refusal_split.py` and the logs in `scrape/`; corrected Dec 29, 2026: this page first said 75 to 90%, without a script).

**Correction (Dec 28, 19:58).** The first version of this page, and the predictions, gave the wrong cause for the low baselines: the bias of a window that closes before slow requests finish. The share in the table is calculated from that bias and ignores that the defaults let only 3 requests run. With 3 the bias is small, as the paper says. [windows.py](windows.py) simulates the window with that limit: the typical baseline is 0.94 (T01) and 0.98 (T10) of the true median, but in 20 and 29% of the windows it falls below 0.8, the point the buffer cannot make up. The same happens with 50 independent samples (15 and 22%). So the cause is chance: 50 requests are too few where the response times change steeply around the median. On the other ten this happens in at most 0.3% of the windows, on the paper's seven in at most 1.3%.

So T1 and T2 held, but the number behind them picked the right services for the wrong reason. The new measure is not a finished rule either: on Microsoft's F7 23% of the simulated windows are too low, and F7 did not lose more than calculated.

**What this changes in the paper.** The statement that the calculation agrees with Envoy's defaults holds for 17 of the 19 services. It leaves out the loss from baselines that are low by chance.

**What helps.** 500 samples and both limits at 51, read at the 90th percentile: at most 0.12% refused on all twelve ([results](recommended/RESULTS.md)).

One run per cell and machine. Response times are from a public trace, scaled to a mean of 80 ms, 64 workers, 70% load.

```
ubuntu-24.04: 24 of 24, worst lag 7 ms
       share  calculated  defaults  both limits 51
  T00   1.18       2.22       2.26       0.02
  T01   0.77       2.23       8.44       1.28
  T02   1.18       2.18       2.20       0.03
  T03   1.18       2.22       2.32       0.03
  T04   1.22       2.16       2.16       0.03
  T05   1.21       2.15       2.19       0.01
  T06   1.26       2.22       2.19       0.02
  T07   1.18       2.16       2.18       0.01
  T08   1.10       2.35       2.35       0.02
  T09   1.10       2.17       2.20       0.02
  T10   0.77       2.22      16.31       0.17
  T11   1.19       2.18       2.20       0.02
  T1 held   {'T01': 3.78, 'T10': 7.35}
  T2 held   ratio 0.99 to 1.05
  T3 FAILED 1.28
  T4 held   7

ubuntu-24.04-arm: 24 of 24, worst lag 25 ms
       share  calculated  defaults  both limits 51
  T00   1.18       2.22       2.16       0.01
  T01   0.77       2.23      13.63       0.92
  T02   1.18       2.18       2.23       0.02
  T03   1.18       2.22       2.24       0.02
  T04   1.22       2.16       2.14       0.01
  T05   1.21       2.15       2.23       0.02
  T06   1.26       2.22       2.20       0.01
  T07   1.18       2.16       2.08       0.02
  T08   1.10       2.35       2.35       0.01
  T09   1.10       2.17       2.14       0.01
  T10   0.77       2.22      15.02       0.15
  T11   1.19       2.18       2.20       0.02
  T1 held   {'T01': 6.11, 'T10': 6.77}
  T2 held   ratio 0.96 to 1.04
  T3 FAILED 0.92
  T4 held   25
```

Raw output is in `raw/`; `python3 judge.py raw` repeats the check.
