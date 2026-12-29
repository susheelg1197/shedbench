# Which watermark do public vLLM setups use, and how often is prefix caching off?
Written December 29, 2026, 14:05. Seen so far: only GitHub's total counts (files with "--watermark" and vllm: shell 136, YAML 62, Python 325, Markdown 200; files with "--no-enable-prefix-caching": shell 3,912, YAML 3,284).

Rule: read the shell, YAML and Python files GitHub returns for "--watermark" with vllm (at most 100 each kind). Leave out copies of vLLM, forks, and files where the word belongs to something else (image watermarks, streaming watermarks). One entry per repository and distinct value. For prefix caching: a sample of 60 repositories from the shell search, sorted by purpose: benchmark, evaluation or training, serving, other.

- W1 (65%): among setups that set a watermark above 0, the middle value is between 0.01 and 0.05.
- W2 (55%): fewer than 40 repositories remain after copies are left out.
- W3 (70%): at least half of the sampled scripts that switch prefix caching off are benchmarks, evaluation or training, not serving.
