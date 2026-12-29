# How much the modelled gains depend on the time model

**Replaced on Dec 29, 2026 by [STAIRS.md](STAIRS.md)**, which reads the time of each step off the GPU's own records. With caching on it gives 2 to 4% on long answers and 0 to 2% on chat, less than this page.

Written Dec 28, 2026, after an independent review of the article draft. No predictions were made for this check.

The time model has a cost per step, per generated token and per other token. With caching off it gives smaller gains than the GPU measured. So the third cost, which prices recomputing, was raised until the gain with caching off came close to the GPU's, and the runs with caching on were repeated with it. Mean gain of the 5% watermark over the default, 3 request sets:

| Case | GPU, caching off | Model, off | Model, on | Third cost times | Matched model, off | Matched model, on |
|---|---|---|---|---|---|---|
| Burst, long answers | 5.5% | 3.9% | 1.7% | 1.32 | 5.5% | 2.6% |
| Burst, chat | 6.4% | 6.1% | 1.4% | 1.05 | 6.4% | 1.5% |
| 1.4 times capacity, chat | 15.1% | 9.6% | 2.2% | 2 | 14.8% | 4.9% (+4.8, +12.0, -2.0) |

Other values of the third cost at 1.4 times capacity, caching on: chat +3.6% (x1.25), +1.8% (x1.5), +1.0% (x2.5: +7.8, -2.1, -2.7); long answers +4.1% (x1.25), +5.0% (x1.5), +7.4% (x2), +7.6% (x2.5). The change is not smooth on chat, because a small shift in time changes which requests meet.

One pair of costs fitted to both workloads together gives larger gains in the bursts, 6.8% on long answers and 2.4% on chat with caching on. It also gives 13.0 and 9.4% with caching off, far above the measured 5.5 and 6.4%, so it is not used.

At 1.0 times capacity with caching on and the unmatched model the gain is +0.3% on chat and 0.0% on long answers.

**Reading:** with caching on, a gain of about 1 to 5% is plausible where requests queue. It is not a measurement. Timed since, Dec 29: 2.5% on long answers and 1.2% on chat in bursts ([results](bursts/RESULTS.md)).
