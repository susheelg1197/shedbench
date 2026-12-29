# The paper's settings on the twelve services: results

**In short.** With 500 samples and both limits at 51, at most 0.12% of healthy requests was refused on every one of the twelve services, and at least 95.5% of the server did useful work at 150% load. With the defaults, two of these services lose 8 to 16% ([results](../RESULTS.md)).

All six predictions, written first ([PREDICTIONS.md](PREDICTIONS.md)), held on both machines.

- **R1, R4:** together with the paper's eight services, these settings have now been tried on 17 of its 19, and none lost more than 0.17% at 70% load. The last two followed the same evening, with the same result: [last-two](last-two/RESULTS.md).
- **R2:** with the median instead of the 90th percentile, at most 0.31% was refused.
- **R3, R5:** on T01, whose response times rise steeply right at the median, the median is the worse choice, as the rule said. At 70% load the difference is tiny (0.12 against 0.10 and 0.07%). Under overload it is 4 to 5 points of useful work.
- With the median, admitted requests were often faster under overload (T00: about 90 against 130 ms), at up to 5 points less useful work.

So on this company's services the 90th percentile is a safe choice. The exceptions known so far are two Microsoft functions with rare, very long calls ([results](../../second-trace/RESULTS.md)).

One run per cell and machine, response times scaled to a mean of 80 ms, 64 workers.

```
ubuntu-24.04: 24 of 24, worst lag 10 ms
       refused at 70%: rec    med | useful work at 150%: rec    med | median ms at 150%: rec    med
  T00               0.07   0.08 |                  97.8   96.8 |                126     91
  T01               0.10   0.12 |                  97.5   93.5 |                133    104
  T02               0.11   0.10 |                  97.8   97.0 |                118    111
  T03               0.09   0.09 |                  97.8   96.9 |                120    107
  T04               0.09   0.10 |                  97.7   96.4 |                115    113
  T05               0.07   0.09 |                  97.6   97.3 |                112    109
  T06               0.09   0.09 |                  95.5   97.2 |                103    106
  T07               0.09   0.10 |                  97.0   97.5 |                121    110
  T08               0.08   0.10 |                  96.2   97.5 |                113     93
  T09               0.09   0.11 |                  98.0   96.6 |                122    112
  T10               0.10   0.22 |                  96.7   95.7 |                130    127
  T11               0.12   0.06 |                  98.0   95.8 |                117    107
  R1 held   0.12
  R2 held   0.22
  R3 held   (0.12, 0.1)
  R4 held   95.5
  R5 held   4.0
  R6 held   10

ubuntu-24.04-arm: 24 of 24, worst lag 8 ms
       refused at 70%: rec    med | useful work at 150%: rec    med | median ms at 150%: rec    med
  T00               0.06   0.10 |                  97.4   96.6 |                135     89
  T01               0.07   0.12 |                  97.4   92.3 |                133     97
  T02               0.09   0.08 |                  97.2   97.1 |                127    110
  T03               0.07   0.07 |                  97.6   97.5 |                120    105
  T04               0.09   0.10 |                  97.7   96.2 |                116    113
  T05               0.07   0.07 |                  97.0   96.3 |                112    114
  T06               0.08   0.10 |                  96.3   97.0 |                 92    107
  T07               0.09   0.10 |                  97.8   97.5 |                116    110
  T08               0.09   0.09 |                  96.5   97.0 |                103     96
  T09               0.10   0.11 |                  98.0   96.8 |                118    110
  T10               0.08   0.31 |                  97.5   95.9 |                123    148
  T11               0.09   0.09 |                  97.8   96.0 |                118    110
  R1 held   0.1
  R2 held   0.31
  R3 held   (0.12, 0.07)
  R4 held   96.3
  R5 held   5.1
  R6 held   8
```

Raw output is in `raw/`; `python3 judge.py raw` repeats the check.
