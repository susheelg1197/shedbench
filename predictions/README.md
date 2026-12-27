# Predictions written before the tests

Each entry is added before the experiment it describes is run. Where the subject has to stay private for a while, for example because maintainers should hear about a fault first, only the SHA-256 of the prediction file is listed. The file itself is added later, together with the result, whether or not the prediction held.

The commit date on GitHub is the public date of an entry.

| No. | Subject | Predictions | SHA-256 | Result |
|---|---|---|---|---|
| 1 | Crash and undo behavior of workflow engines, test plan | in the file | `38fdb3513ab708c9326a8acfae1bc644a3e188f8a675376fc04b60e0c276ea78` | Partly run Dec 26. Two leads tested, both happened: Conductor (stated at 75%) and Temporal's Python sample (80-85%). File follows when the plan is finished |
| 1a | The documented promises it is judged against | none | `19802f749dcf17569d73031401f5167921def5587aa96d8b34900117477c734c` | - |
| 2 | Memory reservation in vLLM's scheduler: more pool sizes and loads | 7 | `0a9ea1b0c53c12b1f33a9423958536f0f5be8efce7ed348fcfc8cb2d5f9a9d77` | [Results](../vllm-kv-admission/RESULTS-2.md): 4 held, 2 missed, and the one given 35% did not happen. [Prediction file](2-vllm-memory-reservation.md) |
| 3 | The same memory settings in seconds, on a free GPU | 7, with [kill rules](3-vllm-memory-gpu.md) | `00aee30467c5a62daed87176f3580dc8d1eb3289441b3b3852a8f380a8f31b51` | [Results](../vllm-kv-admission/RESULTS-GPU.md): 6 of 7 held, no kill rule fired |
| 4 | The same memory settings on Azure's public traces | 7, with a [kill rule](4-vllm-memory-traces.md) | `e923843e6dc9d7d94092eb16b65bc1e3670fa1e469c6b942ea4323bb2688ba27` | [Results](../vllm-kv-admission/RESULTS-TRACE.md): 7 of 7 held |
| 5 | A tuned request limit against a fixed watermark on shifted workloads | 5, with a [kill rule](5-vllm-tuned-limit.md) | `9261b6333b16401e8bb19f9804c4d102b19ce1e00beb486094e0f81e84523091` | [Results](../vllm-kv-admission/RESULTS-CAP.md): 3 held, 2 missed |
| 6 | The GPU check on real chat lengths | 6, with a [fixed consequence](6-vllm-memory-gpu-traces.md) | `4851b905a756bef4e9251acf6362b6232cd32245d180af2cb0c40d8cbb4a3c3c` | [Results](../vllm-kv-admission/RESULTS-GPU-TRACE.md): 5 held, 1 missed; one claim changed as fixed |
| 7 | Third GPU round: a 2% watermark, a tuned limit and equal requests | in the [file](../vllm-kv-admission/PREDICTIONS-GPU-3.md), public since Dec 27, 03:13 EST | `cc805c479821d91397a4a5efc384ed7153174ba9266708be991468f5912d8d5e` | Started Dec 27 and lost about two thirds through, when the computer restarted. No result file was saved and nothing was judged. To be run again from the start |
| 8 | The same memory settings with requests arriving over time, on a GPU | 13, with [fixed consequences](../vllm-kv-admission/gpu/steady/PREDICTIONS.md) | `0a1fdbb3872813cc1a648bb343d565eada486bd1aa365d6aea4319e083a41575` | Not run yet |
