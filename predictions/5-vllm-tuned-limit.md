# Tuned request limit against a fixed watermark on shifted workloads. Written 2026-12-26 19:23 before any run
Question (vLLM RFC #68546, Phase A): how much does a static setting tuned on one workload lose on others?
Setup: same scheduler and harness, 2,048 blocks, bursts of 512 requests, exact caps (these rules ignore max_tokens). Limits tried on running requests: 8, 12, 16, 24, 32, 48, 64, 96. Watermarks: 0.02 and 0.05. Workloads: Azure conversation, Azure code, lognormal (heavy), uniform (short), equal lengths 400 + 1,000 (512 requests).
Time model: time = steps + r x computed tokens, because steps alone always favour the default. r = 0.003, 0.01 and 0.03 of a step per token. These are assumptions, not GPU measurements.
Tuning: the limit with the lowest time on Azure conversation, windows 5-9. Tested on windows 0-4 and on the other workloads. Regret = time against the best rule for that workload, any limit or watermark or the default.
- C1: at r = 0.01, the tuned limit is within 3% of the best on conversation windows 0-4. 75%
- C2: at r = 0.01, its regret is above 10% on at least one other workload. 80%
- C3: at r = 0.01, watermark 0.05 has regret at most 8% on conversation, code, heavy and short. 70%
- C4: on equal lengths, a limit beats watermark 0.05 by more than 5% at r = 0.01. 70%
- C5: the worst regret of watermark 0.05 over the first four workloads is lower than the tuned limit's at all three r. 75%
Kill for "one watermark holds up better than one tuned limit": C5 fails.
