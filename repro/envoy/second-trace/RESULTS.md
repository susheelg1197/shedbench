# A second company's response times: results

**In short.** With the server never over capacity, the paper's findings carry over to Microsoft's functions, with limits. Envoy's defaults and the documentation's example refuse healthy requests here too, though the defaults' loss was not always the calculated one. The paper's settings bring the loss to at most 0.4% on six of eight functions, but not on F7 and F8, where they still refuse 1.1 to 2.5%.

## The fair test: calls drawn independently

Predictions B1 to B5 were written first ([PREDICTIONS-independent.md](PREDICTIONS-independent.md)). B2, B4 and B5 held on both machines, B3 failed on both, and B1 failed on x86 and held on ARM. Requests refused, %, x86 / ARM:

| Function | defaults | calculated | documentation's example | only 500 samples | 500 and both limits 51 | filter off |
|---|---|---|---|---|---|---|
| F1 | 8.2 / 7.8 | 7.3 | 0.02 / 0.02 | 0.08 / 0.09 | 0.06 / 0.06 | 0 |
| F2 | 10.2 / 10.3 | 10.1 | 12.1 / 14.8 | 2.5 / 1.5 | 0.22 / 0.39 | 0 |
| F3 | 4.9 / 4.8 | 5.5 | 9.6 / 6.8 | 0.14 / 0.15 | 0.08 / 0.06 | 0 |
| F4 | 2.2 / 2.3 | 2.3 | 2.5 / 6.8 | 0.10 / 0.08 | 0.08 / 0.08 | 0 |
| F5 | 9.0 / 12.5 | 2.5 | 7.0 / 3.7 | 0.09 / 0.10 | 0.06 / 0.10 | 0 |
| F6 | 11.9 / 10.8 | 11.7 | 0.01 / 0.01 | 0.07 / 0.15 | 0.05 / 0.09 | 0 |
| F7 | 6.9 / 7.7 | 9.8 | 30.9 / 31.1 | 13.5 / 14.4 | 2.1 / 2.5 | 0 |
| F8 | 3.7 / 4.0 | 3.8 | 23.5 / 23.6 | 9.2 / 9.1 | 1.4 / 1.1 | 0 |

- **B1 (defaults within 25% of the calculation on seven of eight):** six on x86, seven on ARM. F5 is far off on both, F7 only on x86 (0.70 of the calculated value, against 0.79). A possible reason for F5, found after seeing the result, led to a test on twelve other services: it picked out the two bad ones, but for a wrong reason, corrected there: [untested-twelve](../untested-twelve/RESULTS.md).
- **B3 (only F7 and F8 lose more than 1% with 500 samples alone):** F2 does too. By the calculation it was just barely below the threshold (0.96), and we expected it to be fine.
- **F7 and F8** have rare calls that are very long. Even 500 samples leave the baseline too low there. Reading the median cures these two but harms F5: [median](median/RESULTS.md).

Raw output is in `raw-independent/`, the judge's output in `judged-independent.txt`.

## The first test: calls in recorded order

**Four of seven predictions failed** ([PREDICTIONS.md](PREDICTIONS.md), written first). Requests refused, %, x86 / ARM:

| Function | defaults | calculated | documentation's example | only 500 samples | 500 and both limits 51 | server over capacity without a filter, % of the time |
|---|---|---|---|---|---|---|
| F1 | 10.5 / 10.2 | 7.3 | 3.0 / 3.6 | 4.1 / 3.0 | 1.2 / 1.3 | 6 |
| F2 | 57.0 / 53.7 | 10.1 | 25.3 / 25.4 | 33.3 / 32.9 | 17.8 / 18.1 | 21 |
| F3 | 16.3 / 15.3 | 5.5 | 7.8 / 8.1 | 8.7 / 7.4 | 3.9 / 3.9 | 13 |
| F4 | 28.4 / 27.0 | 2.3 | 16.9 / 16.8 | 16.1 / 16.6 | 13.2 / 13.0 | 1 |
| F5 | 13.3 / 11.4 | 2.5 | 2.7 / 3.3 | 0.5 / 0.8 | 0.4 / 0.4 | 0 |
| F6 | 26.2 / 26.0 | 11.7 | 21.2 / 21.9 | 22.9 / 24.2 | 14.3 / 14.2 | 22 |
| F7 | 34.0 / 33.6 | 9.8 | 10.7 / 13.0 | 13.6 / 17.4 | 3.9 / 3.9 | 0 |
| F8 | 4.0 / 3.6 | 3.8 | 20.3 / 16.8 | 8.5 / 10.1 | 3.3 / 3.7 | 0 |

The calculation missed seven of eight functions, and the settings recommended for Alibaba's services refused up to 18%.

**Read this before using the table.** The test was not fair to the filter on all functions. In recorded order, two weeks of calls pass in minutes, and on five functions the server is over its capacity for part of the time; there some refusals are right. On F5, F7 and F8 it never is, and the losses there are real. The fair test above keeps the server below capacity throughout.

Raw output is in `raw/`, the judge's output in `judged-order.txt`.

**Correction, Dec 29, 2026.** [PREDICTIONS-independent.md](PREDICTIONS-independent.md) says that the server is never over capacity on all 19 Alibaba services. That holds for calls in recorded order. With calls drawn independently, two of the 19 (KLH and Kra, which have calls of 30 s) are over it for 0.18% of the time, with waits up to 0.08 s ([true_load_alibaba.txt](true_load_alibaba.txt)).
