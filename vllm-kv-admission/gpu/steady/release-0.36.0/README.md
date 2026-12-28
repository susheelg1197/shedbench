# Does vLLM 0.36.0 make the same admission decisions?

The GPU runs used vLLM main 2b62252d with the Python changes of [#66680](https://github.com/vllm-project/vllm/pull/66680) at 9766401f19. vLLM 0.36.0 came out on December 25, 2026. This replays recorded runs on the CPU, through the scheduler of that release, and compares every step: one-token requests, other tokens, waiting and running.

**Yes, for the runs checked.** 16 of 16 steady chat runs (6 with the default, 10 with `--watermark` 0.02 or 0.05; the first two repetitions) are equal at all 37,070 steps. As a control, two runs replayed with the wrong setting differ, from step 263 and step 655 ([output](out.txt)).

**Not covered:** seconds (the release was not run on a GPU), the third repetition, long answers, bursts, asynchronous scheduling, prefix caching, and full reservation, which is not in the release.

Written down before the replay: default runs all equal (85%), watermark runs all equal (85%). Both held.

```
python replay_release.py VLLM_0.36.0_SRC ../../.. .. $(ls ../results/traces/*.json.gz | grep -v full)
```
The source folder needs `vllm/`, `tests/v1/core/`, `tests/v1/kv_connector/` and `tests/utils.py` of the tag; install `../../../requirements.txt` first.
