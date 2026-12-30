# Evidence for and against a small default for vLLM's `--watermark`

### The question
`--watermark` (#44594) is off by default. When the KV cache is full, a request is admitted as soon as its prompt fits, and a running one is often preempted soon after. This page collects what we measured, what we only modelled and what others measured, for and against a small default such as 0.02.

### Measured with prefix caching on (the default)
Asynchronous scheduling, vLLM's other default, was off in our T4 and CPU rows. Not timed yet on a GPU: steady arrivals above capacity with caching on (one of three request sets is done, one run per setting, before the free GPU session ended: 0.02 gave +3.8% on chat and +3.7% on long answers, 0.05 gave +3.9 and +4.1%; on long answers the longest pause was 4.0 s at 0, 4.1 s at 0.02 and 0.6 s at 0.05. Our plan does not judge a workload before all its runs are done, so this is not a result) and asynchronous scheduling on. The same T4 default run differed by up to 4.2% between two passes, more than the chat gain.

| Source | Setup | Watermark | Output tokens/s against 0 |
|---|---|---|---|
| Tesla T4, 1.5B model, 128-request bursts, 3 request sets, two passes | chat / long answers | 0.02 | +1.8 (-2.8 to 6.4) / +3.0% (2.2 to 3.8) |
| same | same | 0.05 | +1.2 (-1.6 to 4.0) / +2.5% (1.5 to 3.6) |
| CPU build of 0.36.0, 0.5B model, 128-request bursts | chat / long answers | 0.05 | +3.8 / +7.8% |
| same | same | 0.02 | +3.2 / +6.7% (24 of 24 jobs; 0.05 in the same jobs: +3.7 / +8.6%) |
| same, steady arrivals above capacity | chat / long answers | 0.05 | +5.3 / +9.0% |
| same, arrivals at 1.2 times capacity, 12 request sets each | chat / long answers | 0.02 | +3.0 (1.6 to 4.4) / +5.0% (2.9 to 7.1); mean first token 3.1 and 2.8 s sooner |
| same | chat / long answers | 0.05 | +3.1 (2.0 to 4.2) / +6.4% (4.1 to 8.8) |
| CPU build of 0.36.0 with all its shipped settings (blocks of 128, 2,048 tokens per step, 128 running), steady overload (1.34 and 1.37 times what the default served), 8 request sets each | chat / long answers | 0.02 | +3.4 (1.9 to 4.9) / +7.7% (4.2 to 11.2); median first token 7.9 and 10.6 s sooner; 0.05 gave +3.2 and +9.9% ([runs](gpu/cpu-timing/results-shipped/README.md)) |
| CPU build, server that only writes answers, prompts delivered ready-made, 128-request bursts | chat / long answers | 0.05 | +9.0 (2.6 to 15.4) / +12.7% (9.0 to 16.5); more than the ordinary server on chat, not certainly on long answers ([runs](gpu/decode-only/RESULTS.md)) |
| pytorch/torchtitan#5951, H100, 9B model | caching not stated, asked | 0.03 / 0.1 | +10.5 / +9.3% (published as 9.5 / 8.6% less wall time) |
| llm-d/llm-d-router#5760 (ZeXi0308), two RTX 4090s, 7B, 0.34.0, prompts of 6,000 to 24,000 tokens, 1 to 4 preemptions per run | multi-turn, three runs | 0.1 | **-3.8 to -5.3%**, end-to-end P90 +7 to +15%, no preemptions |
| same, answers of 1,024 to 4,096 tokens, 3 and 15 preemptions | two runs | 0.1 | +1.1 / -2.2% |

The #5760 rows are the best argument against a large default: 10% of an 81,920-token pool is about half of one such request, so requests wait while there is little repeated work to save. Update Dec 29: the author ran 0.02 on the same cards with a related load: preemptions 33 to 0, output 437 to 435 tok/s, first tokens no sooner (P90 35.1 to 35.5 s, longest 52.8 to 57.7 s) (https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8181705874). A replay of their earlier load (the one that lost 4 to 5% at 0.1) on vLLM's scheduler with a modelled clock (40 traces, caching on) lost 3.6% at 0.1, close to their measurement, and 0.0% at 0.02 (95% interval -0.9 to +0.9%) while removing 90% of the preemptions: https://github.com/susheelg1197/shedbench/blob/main/vllm-kv-admission/gpu/long-prompts/RESULTS.md

The CPU numbers show direction, not GPU size: extra steps are cheap there and repeated tokens expensive. The CPU build turns asynchronous scheduling, vLLM's other default, off. In a replay of 36 bursts per workload with both defaults on, 0.02 gained 1.8 to 2.3% on chat and 3.1 to 4.6% on long answers (modelled, three forms); asynchronous scheduling itself moved these gains by 0.1 points at most: https://github.com/susheelg1197/shedbench/blob/main/vllm-kv-admission/gpu/async/RESULTS.md

### Measured with prefix caching off
| Source | Watermark | Output tokens/s against 0 |
|---|---|---|
| #44594, 7B, GB200 | 0.02 / 0.05 | +4.8 / +5.1% |
| CPU build, 0.5B, bursts, chat / long answers, ordinary server | 0.05 | +13.4 / +14.7% |
| same, server that only writes answers | 0.05 | +26.2 / +19.9% |
| T4, 1.5B, bursts, long answers / chat | 0.05 | +5.5 / +6.4% |
| T4, chat at 1.4x capacity, three runs | 0.02 / 0.05 | +15.4 / +15.1% (95% intervals 3.2 to 27.7 / -0.4 to 30.7) |
| T4, chat at 0.85x capacity | 0.05 | no measurable change |

### What it could cost
- **Traffic that is rarely preempted.** At 0.1 it lost 4 to 5% with large prompts (#5760, above). At 0.02, in a replay of five queues of 512 code-completion requests, 0.02 added at most 13 steps, under 1%, and the token work did not grow. With steady code-completion arrivals at 0.85 to 1.3 times capacity (132 replays, step times from T4 records, caching on) 0.02 changed neither throughput nor the mean first token measurably: https://github.com/susheelg1197/shedbench/blob/main/vllm-kv-admission/gpu/around-capacity/STAIRS.md
- **Servers near capacity.** A replay with caching on and step times from T4 records (36 request sets per workload, 0.85 to 1.2 times capacity): 0.02 cost no throughput at any load (chat +0.2 to +2.3%, long answers 0.0 to +1.9%). Its one cost in the mean was a first token 0.01 s (5%) later on long answers at capacity; the 99th percentile there rose by 0.06 s (from 0.8) and at 1.1 by 0.4 to 0.5 s (from 2.3). 0.05 delayed the mean first token of long answers by 0.03 to 0.04 s (up to 20%) at capacity and 0.09 to 0.13 s (up to 28%) at 1.1. No predictions were written for this replay. Where the clock can be checked with caching on, it runs a little high: it had said +2.7 to 4.8% for 0.05 on the T4's long bursts, timed +2.5%. Against 15 T4 chat runs the replay's tokens/s were within 2.1% in 14 and 7.8% too fast in one, its first tokens up to 34% too early. https://github.com/susheelg1197/shedbench/blob/main/vllm-kv-admission/gpu/around-capacity/HELD.md
- **First token.** The median got worse in #44594 (caching off, 6.6 to 11.8 s at 0.02), in some of our long-answer bursts with caching off, and in the T4 bursts with caching on (long answers 14.6 to 16.6 s at 0.02, all of it from one of three request sets, and 18.0 s at 0.05, later in all three; the mean 25.4 to 24.8 and 25.3 s).
- **Pauses.** On chat with caching on, 0.02 lengthened the longest pause between tokens from 3.4 to 4.0 s in the T4 bursts; 0.05 cut it to 2.7 s. On long answers both cut it (8.8 to 7.6 and 6.6 s).
- **More on first tokens.** With caching on, on the CPU server, the mean came 3.6% (chat) and 5.5% (long answers) sooner at 0.02; under steady overload at 0.05 the median fell from 51 to 43 s on chat and from 52 to 43 s on long answers, but it got worse in 4 of 24 pairs.
- **Small pools with long answers.** 0.02 is too little there: 25% of the work was still repeated in a 16K-token pool (caching off).
- **Equal-length requests that peak together.** A watermark helps only partly (our replay, caching off: 0.05 cut the recomputed share from 58 to 30%). On the load of #77219, whose answers are short, it depends on the cache size (replay, caching off): with their larger cache (1,936 blocks) 0.02 gives the reservation's schedule; with the stock cache (1,716) it had 3 preemptions against 1 for the default and was modelled 1.0% slower. With caching on neither gains on average (https://github.com/susheelg1197/shedbench/blob/main/vllm-kv-admission/gpu/equal-lengths/RESULTS.md); #66680 and #77219 are about that.

### Outside tests, all we found (Dec 28)
2 to 5% was faster in all twelve tests with many preemptions (+1 to +20%, mostly single runs) and changed nothing without them, and nothing measurable with few (33 in 1,039 requests). Most of the large gains are on hybrid models or with caching off; the two dense models gained 5% (#44594) and 1% (vime #508). HyperQwen (syv-ai/HyperQwen#544) already ships 0.03 as its default for many streams, after +3 to +5% on an RTX 3090. 10% was mixed and 20% lost 13 to 26%. Table with links: https://github.com/susheelg1197/shedbench/blob/main/vllm-kv-admission/OUTSIDE-RESULTS.md. vLLM's own recipes already set 0.05 (MiniMax-M3.1-Flash) and 0.02 (some Kimi-K3.1-Pro variants). TorchTitan set its default to 0.1; its author's scheduler model had 0.01 to 0.03 best.

### Would a cleverer rule do much better?
We do not know a limit. An earlier estimate of ours (at most 7.6% over a 5% watermark on chat) assumed a straight-line step cost and was withdrawn on Dec 29. On long answers, the order of the requests matters more than the watermark: longest first gained 12.3% over the order as sent (modelled with recorded step times, gpu/ceiling/STAIRS-ORDER.md).

Runs, code and predictions: https://github.com/susheelg1197/shedbench/tree/main/vllm-kv-admission

## Added Dec 29, 2026: the simpler alternative
In TorchTitan #5216 (H100, one seed) a lower `max_num_seqs` gained as much as the 3% watermark: 288 +12%, 256 +10%, watermark +11%. The number of requests that fits moved between 253 and 337 within one run. Our own replays (RESULTS-CAP.md, modelled time) put a limit tuned on one workload 18 to 32% behind on two others (caching off, assumed cost ratio 0.01). Timed on the CPU build with caching on (112 runs, RESULTS-LIMITS-2.md): a limit tuned to the traffic did as well as an untuned 5% (24 on chat +5.0% against +4.4%, 32 on long answers +7.7% against +8.1%) and, at its best value, better on 120 equal long answers (23, 24, 25: +8.6, +13.4, +4.6%, against +7.7%, mean first token 45 to 57% later). 26 instead of 24 gained 1.8% on chat. Chat's limit gained 4.4% on long answers and delayed their mean first token by 18%. 2% was not compared with limits in timed runs.
