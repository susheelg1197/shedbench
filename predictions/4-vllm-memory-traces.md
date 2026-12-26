# Public trace round: predictions, written 2026-12-26 18:59 before any run
Data: Azure LLM inference traces 2023 (Splitwise, ISCA 2024), conversation and code. Seen before writing: prompt and output length statistics only.
Setup: vLLM's real scheduler (PR #66680 at 9766401f19), 2,048 blocks, prefix caching off, 5 windows of 512 consecutive requests per trace. Arrivals: burst, and the trace's own gaps rescaled to load 1.1. Caps: exact, 1,000 (the largest output in the conversation trace), 4,096. Outputs above the cap are cut to it. 300 runs.
- T1: conversation, burst: the default recomputes between 5% and 30% of computed tokens. 65%
- T2: conversation: watermark 0.05 removes at least 80% of that at a cost of at most 6% of tokens per step. 70%
- T3: conversation, cap 1,000: full reservation loses at least 25% of tokens per step in a burst. 75%
- T4: conversation, exact cap: full reservation loses less than 15%. 65%
- T5: code: the default recomputes under 3%, because outputs are short next to prompts. 75%
- T6: code, cap 4,096: full reservation loses at least 40% in a burst. 70%
- T7: the ranking default or watermark, then fraction, then full holds at cap 1,000 in every trace and arrival pattern. 65%
Kill for the paper's advice: T2 fails by costing more than 10%, or T3 fails by losing under 10%.
