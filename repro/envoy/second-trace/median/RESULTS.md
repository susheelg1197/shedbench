# Reading the median instead of the 90th percentile: results

**In short.** The median cures the two functions on which the paper's settings fall short, and harms one other. Neither percentile is right for every service.

Predictions were written first ([PREDICTIONS.md](PREDICTIONS.md)). M3 and M6 held on both machines. M2, M4 and M5 failed on both. M1 failed on x86 (0.56% on F5, the limit was 0.5%) and held on ARM (0.39%).

- **F7 and F8** (rare, very long calls): refusals at 70% load fall from 2.4 / 2.1% and 1.2 / 1.5% to 0.1% or less, and useful work at 150% load rises by 6 to 8 points.
- **F5:** refusals rise from 0.06% to 0.56 / 0.39%, and useful work under overload falls from 97% to 87%. Its response times rise steeply right at the median: the 55th percentile is 2.2 times the median, the 60th 3.3 times. So its median lies at the edge of a gap, and a small change in the mix of calls moves it a lot.
- **The other five:** at most 0.11% refused with either percentile. Useful work under overload is within 7 points, higher with the median on some and lower on others.
- **The limits of 51 are still needed:** with the median but the lower limits of the documentation's example, F5 refused 2.5 / 3.2%, and under overload F2, F5 and F7 did only 66 to 74% useful work.

What follows for an operator: with 500 samples and both limits at 80% of the workers, take the 90th percentile unless rare calls are very long, and the median unless the response times fall into two groups with the median between them. This rule was made after seeing these results and has not been tested on other services.

One run per cell and machine; response times from eight functions of one public trace.

```
ubuntu-24.04: 24 of 24, worst lag 11 ms
      refused at 70%: rec    med  medlow | useful work at 150%: rec    med  medlow | median ms at 150%: rec  med  medlow
  F1               0.09    0.08    0.13  |                 96.7    97.9    96.8  |          97     87     87
  F2               0.15    0.11    0.16  |                 90.8    93.1    73.0  |          57     37     37
  F3               0.11    0.07    0.13  |                 94.0    96.0    94.2  |          73     61     62
  F4               0.10    0.08    0.10  |                 96.9    96.0    93.9  |         136     81     82
  F5               0.06    0.56    2.50  |                 97.0    87.3    66.1  |         139     39     49
  F6               0.04    0.11    0.14  |                 99.9    92.9    95.9  |          61     58     58
  F7               2.36    0.10    0.08  |                 83.7    90.9    72.3  |          21     24     24
  F8               1.21    0.09    0.12  |                 87.5    95.5    90.6  |          54     59     59
  M1 FAILED 0.56
  M2 FAILED 2.5
  M3 held   1.21
  M4 FAILED 87.3
  M5 FAILED 4 of 8
  M6 held   11

ubuntu-24.04-arm: 24 of 24, worst lag 8 ms
      refused at 70%: rec    med  medlow | useful work at 150%: rec    med  medlow | median ms at 150%: rec  med  medlow
  F1               0.09    0.05    0.09  |                 98.4    98.1    97.1  |          98     88     87
  F2               0.22    0.07    0.13  |                 90.1    92.2    74.4  |          53     36     38
  F3               0.24    0.05    0.16  |                 92.9    95.7    94.8  |          67     60     61
  F4               0.06    0.08    0.10  |                 97.1    96.0    93.4  |         147     80     83
  F5               0.06    0.39    3.20  |                 96.5    87.0    70.0  |         139     42     57
  F6               0.07    0.07    0.12  |                 97.7    95.4    94.9  |          60     58     58
  F7               2.14    0.06    0.09  |                 84.9    91.3    70.2  |          22     25     24
  F8               1.49    0.09    0.12  |                 87.7    94.4    90.0  |          55     62     59
  M1 held   0.39
  M2 FAILED 3.2
  M3 held   1.49
  M4 FAILED 87.0
  M5 FAILED 5 of 8
  M6 held   8
```
