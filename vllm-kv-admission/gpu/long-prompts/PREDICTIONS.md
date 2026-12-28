# Long prompts, few stops: does a 2% watermark lose too?
Written Dec 28, 2026, 16:21, before any run of replay.py.

ZeXi0308 ([llm-d router #5760](https://github.com/llm-d/llm-d-router/issues/5760)) measured -4.3, -3.8 and -5.3% output tokens per second with a 10% watermark on two RTX 4090s: prompts of 6,000 to 24,000 tokens, 1 to 4 preemptions per run. 2% was not tried. We have no such GPUs, so this is a replay: vLLM's own scheduler, prefix caching on, with a modelled clock.

**Load,** from their description: two servers of 5,120 blocks of 16 tokens; 30 sessions of 4 turns, sessions arriving at 0.2 per second; first prompt 6,000 to 10,000 tokens; every later prompt is the previous prompt and answer grown by 10 to 30%; answers of 512 to 1,024 tokens; next turn after a pause of 2 s on average. Requests go to the server with the best sum of queue (2), free cache (2) and prefix match (3).
**Clock,** from their published numbers, not from their watermark rows: 20 ms per step, 1 ms per running request, 0.14 ms per prompt token, 2,048 tokens per step. (Longest pause 0.33 s without preemptions; first token in 0.9 s on their lightest trace.)
**Runs:** 40 random traces, each with 0, 2, 5 and 10%.

| | Prediction | Chance |
|---|---|---|
| V1 | **Validity test.** 10% changes mean throughput by -2 to -8% (they measured -4.5%). If this fails, the replay says nothing about 2% and we will say so | 55% |
| V2 | **Validity test.** The default is preempted 1 to 8 times per run on average (they saw 1 to 4) | 65% |
| P1 | 2% loses less than half of what 10% loses | 75% |
| P2 | 2% is within 1% of the default on average | 65% |
| P3 | 2% removes at least half of the preemptions | 45% |

**Added after six trial traces, before the 40:** the model is slower than the real servers (274 against about 341 output tokens per second at the default). So a second run with a faster clock (14 ms, 0.8 ms, 0.10 ms; 20 traces) checks whether the answer depends on that. It is a check, not a prediction. The first six of the 40 traces were seen.
