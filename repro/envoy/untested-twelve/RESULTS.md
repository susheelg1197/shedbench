# Envoy's defaults on the twelve untested services: results

**In short.** On two of the twelve services the defaults refuse 8 to 16% of healthy requests, not the 2.2% that the paper's calculation gives. Which two was predicted before the runs, from their response times alone. On the other ten the calculation is right within 5%.

Predictions were written first ([PREDICTIONS.md](PREDICTIONS.md)). T1, T2 and T4 held on both machines. **T3 failed on both:** with both limits at 51, T01 still loses 1.3% on x86 and 0.9% on ARM, not at most 0.5%.

| | Share (median baseline with its 25% buffer / true median) | Calculated, % | Defaults refuse, %, x86 / ARM | Both limits 51, % |
|---|---|---|---|---|
| T01 | 0.77 | 2.2 | 8.4 / 13.6 | 1.28 / 0.92 |
| T10 | 0.77 | 2.2 | 16.3 / 15.0 | 0.17 / 0.15 |
| other ten | 1.10 to 1.26 | 2.2 to 2.4 | 2.1 to 2.4 | at most 0.03 |

**Why.** The defaults lose requests in two ways. While Envoy measures, it lets only 3 requests run; that loss is what the paper calculates. On services with a share below 1, the measured baseline is also too low, so healthy traffic looks slow and the limit stays low between measurements. The paper describes that second loss only for the documentation's example. The defaults have it too.

**What this changes in the paper.** The statement that the calculation agrees with Envoy's defaults holds for services with a share of 1.04 or more: the paper's seven and these ten. No service between 0.77 and 1.04 was tested here with Alibaba's data; of Microsoft's functions, which were read before this rule was made, F2 (0.96) and F7 (0.98) did not lose more than calculated.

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
