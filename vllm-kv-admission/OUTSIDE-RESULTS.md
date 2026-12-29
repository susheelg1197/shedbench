# What others measured with vLLM's `--watermark`
The outside tests found by searching GitHub on Dec 28, 2026 (issues, pull requests and comments of all projects), and one of Dec 29 that its author ran after [we asked about 2%](https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8164307323). None is ours. Change is output tokens per second against `--watermark 0`; where a source gives run time, time saved is turned into throughput. "Stops" are preemptions without the watermark.

| Source | Setup | Watermark | Change | Stops at 0 |
|---|---|---|---|---|
| [vLLM #44594](https://github.com/vllm-project/vllm/pull/44594) (njhill) | GB200, Qwen2.5-7B, caching off, answers of about 5,000 tokens | 2% | +4.8% | 1,065 |
| same | same | 5% | +5.1% | |
| same | same | 10% | +2.2% | |
| same | same | 15% | +0.5% | |
| [TorchTitan #5951](https://github.com/pytorch/torchtitan/pull/5951) (felipemello1) | H100, Qwen3.5-9B, small cache, two runs | 3% | +10.5% | 783 |
| same | same | 10% | +9.3% | |
| same | enough memory | 3% | +0.2% | 0 |
| same | several turns, enough memory | 3% | -0.4% | 0 |
| [TorchTitan #5216](https://github.com/pytorch/torchtitan/pull/5216) (felipemello1) | H100, one seed | 3% | +11% | 346 per 1,000 steps |
| [vime #508](https://github.com/vllm-project/vime/issues/508) (ryankert01) | RTX 6000 Ada, Qwen3.5-4B, one run | 5% | +20.1% | 5,531 |
| same | vLLM alone, without vime | 5% | +20.0% | not given |
| same | with draft tokens (MTP) | 5% | +1.2% | 2,589 |
| same | MTP, two GPUs | 5% | +7.2% | 1,797 |
| same | Qwen3-4B | 5% | +1.3% | 3,319 |
| [llm-d router #5760](https://github.com/llm-d/llm-d-router/issues/5760) (ZeXi0308) | two RTX 4090s, Qwen2.5-7B, caching on, prompts of 6,000 to 24,000 tokens, three runs | 10% | -5.3 to -3.8% | 1 to 4 |
| same | answers of 1,024 to 4,096 tokens, two runs | 10% | -2.2, +1.1% | 15, 3 |
| [same author, Dec 29](https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8181705874) | two RTX 4090s, vLLM 0.35.0, 85% requests on two shared 16k-token prompts and 15% documents of 12,000 to 24,000 tokens, 1,039 requests, one table | 2% | -0.5% (437 to 435) | 33 |
| [HyperQwen #544](https://github.com/syv-ai/HyperQwen/pull/544) (mhenrichsen) | RTX 3090, Qwen4-35B-A3B, caching off, one start per value, 96 streams, 440-token prompts | 3% | +5.4% | 55 |
| same | 444-token prompts, 120 s | 3% | +3.0% | 87 |
| same | 844-token prompts | 3% | +4.2% | 68 |
| same | the three loads above | 6% | +3.6, +1.8, +3.7% | |
| same | three loads that fit in the cache | 3% | 0.0, -0.2, 0.0% | none reported |
| [vLLM #69418](https://github.com/vllm-project/vllm/issues/69418) (123123213weqw) | RTX 4090 D, Qwen3.5-4B, short bursts, caching off | 20% | -13.4% | 10 |
| same | 96-token control load | 20% | -25.8% | not given |

## A request limit did as well in the one test that compared them
In TorchTitan #5216 (one seed, prompts of 256 tokens, answers of 400 to 9,000), lowering `max_num_seqs` from 400 to 288 gained 12% and to 256 gained 10%, against 11% for the 3% watermark. The author preferred the watermark because the number of requests that fits moved between 253 and 337 within one run. This was missing here until Dec 29, 2026. The descriptions of the other tests above give no such comparison.

## What the rows say together
- **2 to 5%, with many stops: faster in all twelve rows**, by 1 to 20% (one row gives no stop count). With no stops it changed nothing measurable (three rows). With few stops (33 in 1,039 requests, the row of Dec 29) 2% removed all of them and throughput stayed the same; the first token came no sooner (90% within 35.5 s instead of 35.1 s). [Pauses inside an answer](https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8182340007) got shorter: 8 requests waited more than 1 s for a next token without the watermark, none with it, and the worst pause fell from 3.34 to 0.40 s.
- **6%:** still faster than none, but slower than 3% on the same three loads. HyperQwen now ships 3% by default in its mode for many streams. The price was a first token 0.6 to 0.8 s later.
- **10%: mixed.** Faster in two sources with many stops, slower in four of five runs with few stops.
- **20%: slower** in both rows.
- Before all of this was collected, felipemello1 had already found the same shape in a CPU model of vLLM's scheduler: 1 to 3% best, 5% within 1% of the best in 2 of 10 loads, 10% worse than none in 8 of 10 (in #5951, and with a table in [#5239](https://github.com/pytorch/torchtitan/pull/5239)).

## Not throughput, or no number
- [vLLM #74863](https://github.com/vllm-project/vllm/issues/74863) (jwojciechows): 5 and 10% "changed preemptions and hits very little" on a hybrid model, two-turn chats.
- [Tanguille/cluster #5322](https://github.com/Tanguille/cluster/pull/5322): a running installation, Qwen 27B, 5%: stops went from 117 in 17 hours to 5 in 7 days. Not a controlled test; other settings and traffic may have changed.
- Settings in published recipes, no comparison given: vLLM's own recipes set 5% in some variants of [MiniMax-M3.1-Flash](https://github.com/vllm-project/vllm/blob/main/recipes/models/MiniMaxAI/MiniMax-M3.1-Flash.yaml) and 2% in some variants of [Kimi-K3.1-Pro](https://github.com/vllm-project/vllm/blob/main/recipes/models/moonshotai/Kimi-K3.1-Pro.yaml); NVIDIA Dynamo sets 5% for [Mistral Large 4](https://github.com/ai-dynamo/dynamo/blob/main/recipes/mistral-large-4/vllm/disagg-gb300-agentic/deploy.yaml).

## Limits
- People report gains more often than losses, so the 2 to 5% rows probably look better than the truth.
- Most rows are one or two runs. Five of the twelve rows at 2 to 5% are gains of 1 to 5%.
- **Most of the gains are not from dense models with caching on.** Qwen3.5 is a hybrid model (vime #508 says so), which covers TorchTitan #5951 and vime's rows except Qwen3-4B; vLLM #44594 and HyperQwen had caching off. The two dense models with many stops gained 5% (#44594, caching off) and 1% (vime, Qwen3-4B).
- The vime rows compare the time of whole training steps, which end with the last answer, so they are only roughly throughput.
- Models, cards and loads all differ; do not average the rows.
- Our [replay with modelled time](gpu/long-prompts/RESULTS.md) of the first #5760 load lost 3.6% at 10% and showed no measurable change at 2% (within about 1%). The 2% run of Dec 29 on a related load agrees.
- We may have missed tests outside GitHub. Corrections are welcome as an issue here.
