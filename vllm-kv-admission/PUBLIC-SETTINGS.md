# Which watermark do public vLLM setups use, and how often is prefix caching off?
Written December 29, 2026, 14:05. Seen so far: only GitHub's total counts (files with "--watermark" and vllm: shell 136, YAML 62, Python 325, Markdown 200; files with "--no-enable-prefix-caching": shell 3,912, YAML 3,284).

Rule: read the shell, YAML and Python files GitHub returns for "--watermark" with vllm (at most 100 each kind). Leave out copies of vLLM, forks, and files where the word belongs to something else (image watermarks, streaming watermarks). One entry per repository and distinct value. For prefix caching: a sample of 60 repositories from the shell search, sorted by purpose: benchmark, evaluation or training, serving, other.

- W1 (65%): among setups that set a watermark above 0, the middle value is between 0.01 and 0.05.
- W2 (55%): fewer than 40 repositories remain after copies are left out.
- W3 (70%): at least half of the sampled scripts that switch prefix caching off are benchmarks, evaluation or training, not serving.

## Result (December 29, 2026)
GitHub returned 149 files. Most are copies of vLLM's own benchmark script. Without copies, 14 repositories set a value above 0; vLLM does so with two values, so 15 entries:

| Who | Value | What for |
|---|---|---|
| vLLM, [recipe for MiniMax-M3.1-Flash](https://github.com/vllm-project/vllm/blob/906ca8b5d9/recipes/models/MiniMaxAI/MiniMax-M3.1-Flash.yaml) | 0.05 | decode servers in several presets, with caching on in the GB300 one; also one preset without a separate decode server |
| vLLM, [recipe for Kimi-K3.1-Pro](https://github.com/vllm-project/vllm/blob/906ca8b5d9/recipes/models/moonshotai/Kimi-K3.1-Pro.yaml) | 0.02 | decode servers, AMD presets |
| NVIDIA Dynamo, [recipe for Mistral Large 4](https://github.com/ai-dynamo/dynamo/blob/4724d457fb/recipes/mistral-large-4/vllm/disagg-gb300-agentic/deploy.yaml) | 0.05 | GB300 deployment |
| syv-ai/HyperQwen | 0.03 | many-stream mode |
| joesinvestments/glm52-spark-kit | 0.02 | launch scripts |
| SliverFold/LLM-Manager | 0.05 | on for every GPU vendor |
| chenxin199305, four repositories | 0.05 | RTX 4090 serving |
| Jackie2049/perpetual-learning | 0.05 | runbook |
| Tufalabs/arc-prize-2026, hav4ik/arcprize2026-arcagi2, 0x7067/rtx3090-llm-lab, farhanishraq17/BakeNekos-AIMO-Large-Interpretability | 0.10 | competition and test runs |

- W1 held: the middle value is 0.05.
- W2 held: 14 repositories.
- W3 not judged: the names and descriptions of the 60 sampled repositories do not tell benchmark from serving reliably. Both kinds are among them.

**vLLM gives a reason but no measurement.** The MiniMax recipe says that 5% makes extra requests "wait in the queue instead of preempting running ones". No recipe says what the setting gains or costs.

**In papers** (found by reading, not by this search, so not counted above): MemStretch ([arXiv 2612.41918](https://arxiv.org/abs/2612.41918), Tsinghua and Tencent, December 25, 2026) sets a 6% watermark on its vLLM decode servers, also without saying what it gains.

**Prefix caching off is a real setting, not only a test condition.** In that recipe's example with separate prefill and decode servers, the decode server runs with `--watermark 0.05` and `--no-enable-prefix-caching`. Some other presets there leave caching on for decode. Our runs with caching off are closer to such a server than we had said, but not the same: a decode server receives its prompts already computed. We tested that afterwards, on a CPU: the 5% watermark gained more there, on long answers with caching on not certainly. With a T4's step times only chat would gain clearly more (modelled) ([results](gpu/decode-only/RESULTS.md)).

Limits: GitHub's search does not index every file and stops at 100 results per query here; private setups cannot be seen. A value in a file does not show that anybody measured it. vLLM's default is still 0.
