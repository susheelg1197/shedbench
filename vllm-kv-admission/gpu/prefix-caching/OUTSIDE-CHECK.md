# Can the replay reproduce somebody else's measurement?
Written 2026-12-28 07:17 before any of these runs.

[TorchTitan #5951](https://github.com/pytorch/torchtitan/pull/5951) timed vLLM's watermark on an H100: 768 sequences in groups of 16, 300-token prompts, lognormal answers (median 768, cap 3,072), 512 in flight, 2,048 tokens per step, 992 cache blocks. Stops: 783 / 58 / 11 at a watermark of 0 / 0.03 / 0.1. Steps: 6,077 at 0.03 and 6,319 at 0.1. Run time against no watermark: -9.5% and -8.6%.

Its engine code never sets `enable_prefix_caching`, and vLLM then leaves caching on for this model. An earlier pull request, [#5216](https://github.com/pytorch/torchtitan/pull/5216), timed +11% tokens per second at 0.03 with the same engine settings and longer answers.

Not published, so assumed here: 256 tokens per block (their rule for older GPUs), a shared prompt inside each group, the spread of the answer lengths (sigma 0.6, 0.8 and 1.0 are all run), first come first served in place of their priority rule. Their model has hybrid attention, and the replay treats it as plain attention.

- X1 (50%): for at least one spread, all three stop counts are within a factor of 2 of the published ones.
- X2 (80%): 0.03 needs fewer steps than 0.1 for every spread.
- X3 (60%): caching saves less than half of the default's repeated tokens.

| Caching | Spread | Setting | Stops, each run | Steps | Tokens computed / generated |
|---|---|---|---|---|---|
| on | 0.6 | default | 846, 770 | 4394, 4341 | 1.232, 1.230 |
| on | 0.6 | wm0.03 | 479, 492 | 4479, 4431 | 1.165, 1.176 |
| on | 0.6 | wm0.1 | 249, 255 | 4608, 4564 | 1.119, 1.121 |
| on | 0.8 | default | 1010, 774 | 4456, 4364 | 1.254, 1.216 |
| on | 0.8 | wm0.03 | 566, 500 | 4756, 4530 | 1.173, 1.171 |
| on | 0.8 | wm0.1 | 332, 325 | 5150, 4789 | 1.127, 1.136 |
| on | 1.0 | default | 1246, 1154 | 5413, 5162 | 1.300, 1.283 |
| on | 1.0 | wm0.03 | 681, 632 | 5709, 5283 | 1.193, 1.192 |
| on | 1.0 | wm0.1 | 325, 344 | 6144, 6095 | 1.122, 1.127 |
| off | 0.6 | default | 694, 733 | 5065, 5166 | 1.746, 1.764 |
| off | 0.6 | wm0.03 | 260, 266 | 5099, 5223 | 1.511, 1.514 |
| off | 0.6 | wm0.1 | 148, 154 | 5262, 5420 | 1.434, 1.433 |
| off | 0.8 | default | 829, 680 | 5534, 5159 | 1.764, 1.726 |
| off | 0.8 | wm0.03 | 269, 256 | 5623, 5225 | 1.478, 1.498 |
| off | 0.8 | wm0.1 | 147, 132 | 5872, 5480 | 1.396, 1.417 |
| off | 1.0 | default | 827, 887 | 6153, 6161 | 1.736, 1.773 |
| off | 1.0 | wm0.03 | 301, 307 | 6154, 6166 | 1.472, 1.479 |
| off | 1.0 | wm0.1 | 150, 177 | 6163, 6178 | 1.375, 1.393 |

- **X1 missed.** Without a watermark the stops are close to the published 783. With one they are not: 479 to 681 at 0.03 with caching on (published 58), and 249 to 344 at 0.1 (published 11).
- **X2 held:** 0.03 needs fewer steps than 0.1 in every run.
- **X3 missed:** caching saves 46 to 62% of the default's repeated tokens, and more than half in five of the six runs.

**Reading:** the replay does not reproduce how well the watermark worked in that test. Which assumption is wrong is not known: the hybrid model, the order of requests, the block size or the spread. The measured gains there are 9 to 11%. The time model gives 1 to 5% with caching on for our workloads.

**Correction to the text above, found after the runs:** whether caching was on in their timing is not known. The engine leaves it on, but the project's guide for benchmarks describes a script that switches it off, and the pull requests do not say which one was used. So this test neither supports nor contradicts the 1 to 5%. It does show that the replay can understate how well a watermark works for another model.
