# A second company's response times: results so far

**First test, calls in recorded order: four of seven predictions failed** ([PREDICTIONS.md](PREDICTIONS.md), written first). Requests refused, %, x86 / ARM:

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

**Read this before using the table.** The test was not fair to the filter on all functions. In recorded order, two weeks of calls pass in minutes, and on five functions the server is over its capacity for part of the time; there some refusals are right. On F5, F7 and F8 it never is, and the losses there are real. The rerun that keeps the server below capacity throughout is under way: [PREDICTIONS-independent.md](PREDICTIONS-independent.md).

Raw output is in `raw/`, the judge's output in `judged-order.txt`.
