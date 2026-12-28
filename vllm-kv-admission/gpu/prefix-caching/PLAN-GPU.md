# On a GPU: the steady runs at 1.4 of capacity with prefix caching on
Written 2026-12-28 06:43, before any GPU run with caching on. Known: every result in README.md of this folder.

**Runs.** The notebook, engine, card type and request sets of ../steady; chat and long answers, load 1.4, seeds 0 to 2; default, watermark 2% and 5%; 18 runs in 9 engine starts, order rotated, about an hour. The cache is emptied before each run, so only stopped requests can find blocks again. Code: gpu_caching.py (tested only on the stand-in engine so far).

| | Prediction | Probability |
|---|---|---|
| C1 | Chat: the 5% watermark serves more tokens than the default in all three runs | 70% |
| C2 | Chat: its mean gain is between 1% and 8% (15.1% with caching off) | 70% |
| C3 | Long answers: its mean gain is between 1% and 6% | 65% |
| C4 | Chat: the default with caching on serves more tokens than it did with caching off, in all three runs | 80% |
| C5 | The two watermarks are within 2% of each other on both workloads, on average | 65% |

**Fixed consequences**
- C1 fails and the mean gain on chat is below 1%: the article may recommend a watermark only for servers with caching off, and the proposal to change vLLM's default is dropped.
- C2 fails high (above 8%): the modelled figures leave the article's key points and the measured ones replace them.
- C4 fails: the advice "keep prefix caching on" is removed.
- A run counts only if answer lengths, stop counts and token counts agree, as before. If fewer than 18 runs finish, the missing ones are named and nothing is judged for that workload.
