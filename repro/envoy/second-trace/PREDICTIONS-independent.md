# The second company's response times, drawn independently: predictions
Written December 28, 2026, 18:51 (US Eastern), before any of these runs.

**Why a second test.** The first one ([PREDICTIONS.md](PREDICTIONS.md)) replays the calls in recorded order, and that turned out to be unfair to the filter. Two weeks of calls pass in minutes, so slow changes of a function become long stretches of slow calls. Without any filter the server is then over its capacity for up to 22% of the time on five of the eight functions, and 5 to 51% of the requests have to wait ([true_load_azure.txt](true_load_azure.txt)). Refusing some of them is the filter's job. This was noticed after about half of the first test had been read; A1 and A5 were failing by then. The first test is still judged as it was written.

The same check on all 19 Alibaba services ([true_load_alibaba.txt](true_load_alibaba.txt)): never over capacity, at most 1.3% of the requests wait, none for more than 0.03 s. The paper's refusals are not explained this way.

**What runs.** The same 40 settings with calls drawn independently, which keeps the server below capacity throughout.

**Where the predictions come from.** The paper's calculation gives the 90th percentile that Envoy reads when a window closes. Envoy adds a buffer of 25%. If the reading with the buffer is still below the true value, the limit falls to its floor and healthy requests are refused. By that rule, from `calculated.txt`: with 50 samples F2, F3, F4, F5, F7 and F8 are below it and F1 and F6 above; with 500 samples F7 (0.41), F8 (0.85) and, just barely, F2 (0.96) are below. Envoy also adds the square root of the limit as headroom, so a ratio g settles near (1/(1-g))^2 places: about 600 for F2, 44 for F8, 3 for F7. The server needs about 45, so F2 should be fine and F7 and F8 not.

| | Prediction, on each machine | Confidence |
|---|---|---|
| B1 | `def`: refused within 25% of the calculated value for at least 7 of 8 | 70% |
| B2 | `docs`: more than 1% refused on F2, F3, F4, F5, F7 and F8, and less on F1 and F6 than on any of these | 55% |
| B3 | `n500`: more than 1% refused on F7 and F8, at most 1% on the other six | 58% |
| B4 | `rec`: more than 0.5% refused on F7 and F8, at most 0.5% on the other six | 58% |
| B5 | `off`: 0.00%; no group void | 90% |

B3 and B4 would be a limit of our own advice: 500 samples and higher limits are not enough for a function whose slow calls are rare and very slow.
