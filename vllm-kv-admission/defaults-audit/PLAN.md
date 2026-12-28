# How often does a vLLM speed claim say whether prefix caching was on?
Written 2026-12-28 15:36, before any pull request of the sample was read. Seen before: #44594 (says off).

**Why.** Paper 5's first message is "check the defaults before you tune". Our own runs, and vLLM's own watermark benchmark, had prefix caching off. Is that usual, and do such claims say so?

**Sample.** Merged vllm-project/vllm pull requests, merged 2026-06-28 to 2026-12-27, with "[Perf]" in the title. All of them if fewer than 150, else 150 drawn at random (Python random, seed 5, from the list sorted by number).
**Kept:** the description (as it stands today, not comments) gives a measured before-and-after number for output or total tokens per second, requests per second, first-token time or time between tokens, from a running server or offline engine. Micro-benchmarks of one function are out.
**Coded for each:** does the text or a command in it state prefix caching: "off", "on", or "not stated"? A flag such as --no-enable-prefix-caching counts as stated. "Not stated" does not mean wrong: the default is on, and with random prompts it changes little.

| | Prediction | Probability |
|---|---|---|
| A1 | At least 25 of the sample are kept | 85% |
| A2 | Among those kept, "not stated" is more than 60% | 85% |
| A3 | Among those that state it, "off" is more common than "on" | 70% |

**Rules.** An automatic keyword pass finds candidates; every kept one is read in full once. Coding was done by an AI system alone; a second independent coder codes a random 30 of the kept ones or all if fewer, and the agreement is reported. No author is named or blamed: only counts are published. Used in the article as one sentence at most, and only if agreement is at least 85%.
**Prior work.** 2609.04748 says model evaluations rarely report cache settings; 2507.09019 gives a general checklist. We found no count for performance pull requests (two searches), so write "we found none", not "first".
