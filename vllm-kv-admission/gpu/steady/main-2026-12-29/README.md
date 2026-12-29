# Does vLLM's main of December 29, 2026 still make the same admission decisions?

After release 0.36.0, [#75724](https://github.com/vllm-project/vllm/pull/75724) and [#78601](https://github.com/vllm-project/vllm/pull/78601) changed the code around admission. This repeats the [0.36.0 check](../release-0.36.0/README.md) on main at `37a335e1d3`, and adds a comparison with prefix caching on.

**Yes, in every case checked.**

| Check | Result |
|---|---|
| Recorded GPU runs replayed step by step (steady chat, caching off) | 16 of 16 runs equal, all 37,070 steps |
| Control: two runs replayed with the wrong setting | both differ, from steps 264 and 643 |
| The build used in the GPU runs against main, caching on: short and long answers, bursts and steady arrivals, watermark 0, 0.02, 0.05 and 0.1, three seeds, 512 requests | 48 of 48 cases identical: stops, steps, repeated work and modelled times; 39 cases had stops (3,091 in all) |

**Not covered:** seconds (nothing here ran on a GPU), asynchronous scheduling, speculative decoding, caches loaded from outside the GPU, and full reservation, which is not in main.

Both results were predicted in writing before the runs.

```
python ../release-0.36.0/replay_release.py VLLM_SRC ../../.. .. $(ls ../results/traces/*.json.gz | grep -v full)     # out.txt
python compare_builds.py ../../.. VLLM_SRC main.json      # once per build; compare with pinned.json
```
