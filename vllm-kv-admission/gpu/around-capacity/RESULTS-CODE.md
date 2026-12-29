# Code completion near capacity: results
**Repeated on Dec 29, 2026 with recorded step times: [STAIRS.md](STAIRS.md).** The finding for 2% stays, 5% looks worse. Use the numbers there.

132 of 132 planned replays, all five predictions held ([PREDICTIONS-CODE.md](PREDICTIONS-CODE.md), published first). vLLM's scheduler with prefix caching on and the T4's modelled clock; no model and no GPU.

**In short.** This is the traffic with the least to gain: the default stopped 0.5 to 1.5 requests per 75 seconds. A 2% watermark changed the served tokens by -0.15 to +0.56% on average and made the mean first token at most 0.06 s later (0.6% of a 9.3 s wait). At 5% the delay was 0.02 to 0.14 s, at most 1.8%.

11 separate request sets per load; changes are the watermark minus the default on the same requests, with 95% intervals.

| Load | Watermark | Stops per set: default, watermark | Tokens/s | Mean first token, s: default, change | Median, change | 99th percentile, change | Longest pause, s: default, change |
|---|---|---|---|---|---|---|---|
| 0.85 | 0.02 | 0.5, 0.0 | -0.15% (-0.49 to +0.18) | 1.95, +0.004 (-0.008 to +0.016) | -0.017 | -0.032 | 2.07, +0.02 |
| 0.85 | 0.05 | 0.5, 0.0 | -0.16% (-0.58 to +0.26) | 1.95, +0.020 (-0.002 to +0.043) | +0.022 | +0.065 | 2.07, -0.06 |
| 1.0 | 0.02 | 0.5, 0.0 | +0.12% (-0.29 to +0.53) | 4.58, +0.022 (+0.004 to +0.039) | +0.034 | +0.044 | 2.19, -0.12 |
| 1.0 | 0.05 | 0.5, 0.0 | +0.21% (-0.10 to +0.52) | 4.58, +0.083 (+0.024 to +0.141) | +0.083 | +0.284 | 2.19, -0.11 |
| 1.1 | 0.02 | 0.9, 0.0 | +0.28% (-0.11 to +0.66) | 9.26, +0.058 (+0.024 to +0.092) | +0.084 | +0.022 | 2.16, -0.02 |
| 1.1 | 0.05 | 0.9, 0.0 | +0.42% (-0.22 to +1.07) | 9.26, +0.143 (+0.068 to +0.218) | +0.180 | +0.231 | 2.16, +0.06 |
| 1.3 | 0.02 | 1.5, 0.0 | +0.56% (+0.06 to +1.06) | 20.66, +0.012 (-0.061 to +0.085) | +0.016 | +0.057 | 2.15, -0.03 |
| 1.3 | 0.05 | 1.5, 0.0 | +0.65% (-0.10 to +1.39) | 20.66, +0.116 (+0.032 to +0.199) | +0.147 | +0.111 | 2.15, +0.05 |

- D1 held   [-0.15]
- D2 held   [0.23, 0.48]
- D3 held   [0.28, 0.56]
- D4 held   [0.65]
- D5 held   [0.06]

Single sets ranged from -1.7 to +2.4% in served tokens. The clock was fitted to chat and long answers, not to code, and ran up to 10% too fast near capacity on chat ([RESULTS.md](RESULTS.md)); on prompts of about 1,200 tokens its error is not known. Load 1.0 is an average: what the default can serve differed from 60 to 90 tokens per second between sets.

Rebuild: `python gpu/around-capacity/judge_code_capacity.py gpu/around-capacity/runs-code.json`
