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

**Added 2026-12-28 10:24, still before any GPU run with caching on.** Two outcomes for chat had no fixed consequence:
- C1 fails, but the mean gain is 1 to 8%: three runs do not settle it. The article prints all three numbers and says "try it and time it". The proposal to change vLLM's default is not posted.
- C1 holds, but the mean gain is below 1%: the article says the gain is too small to matter in this case. The proposal is not posted.
- If C1 fails and the mean is above 8%, the measured figures are used, with all three numbers.

**Added 2026-12-29 04:30, still before any steady GPU run with caching on.** The bursts with caching on had started. The ranges and probabilities were written after two runs of the default had been read; the third, and the first watermark run (chat burst 0 at 5%, 78.2 s against 76.5 s), were seen before this was pushed, and nothing was changed after them. The same request sets replayed with a clock that includes the cost of cached context, three forms ([context_steady.py](context_steady.py)). Nobody but its author has checked this script yet; it is here so that the forecast is dated before the runs. The consequences above do not change.

| Mean of three sets | 2% | 5% | Timed with caching off |
|---|---|---|---|
| Chat, caching off | +10.5 to +11.7% | +10.1 to +11.3% | +15.4 and +15.1%: the clock is 4 to 5 points too low |
| Chat, caching on | +2.8 to +3.3% | +2.0 to +2.6% | |
| Long answers, caching off | +7.1 to +7.6% | +7.5 to +8.0% | first set only: +6.7 and +7.9% (clock: +7.7 to +8.3 and +7.4 to +8.1%) |
| Long answers, caching on | +3.8 to +6.6% | +3.7 to +6.7% | |

| | Prediction | Probability |
|---|---|---|
| C6 | Chat: 5% gains 0 to 6% on average | 70% |
| C7 | Chat: 2% gains 1 to 7% on average | 70% |
| C8 | Long answers: 5% gains 2.5 to 8% on average | 70% |
| C9 | Chat: every run of the default is within 8% of the modelled tokens per second (395 to 397, 365 to 368, 355 to 356) | 50% |

**Checked 2026-12-29 04:37, before the steady runs; the predictions above stay as they are.** An independent check found the replay faithful (same requests, arrivals, window and pieces) and the clock about 4% too fast on chat. The reason found: a step also gets slower as the memory fills, by 0.65 ms per 1,000 tokens held at the same number of running requests (42,007 recorded steps without prompt work, r 0.85 on long answers and 0.81 on chat). The clock knows only the number of requests. So C6 and C7 are more likely too low than too high, by about 1 to 2.5 points, and the default will probably come out 3 to 6% below the speeds in C9. This was seen after the first pass of chat bursts at 5% and two of three at 2%.

**Forecast with the second clock, 2026-12-29 04:56, before the steady runs.** [held_steady.py](held_steady.py) puts the cost of held context into the replay itself. That takes back the note above: it guessed that C6 and C7 were 1 to 2.5 points too low, but with the cost in place chat comes out at about 2%, no higher. The guess had carried the caching-off errors over to caching on.

| Caching on, 1.4 times capacity | 2% | 5% | Full reservation, exact limit (not timed here) |
|---|---|---|---|
| Chat, mean of three sets, range over three forms | +1.6 to +1.8% | +1.9 to +2.1% | -0.8 to -0.9% |
| Long answers | +4.1 to +5.7% | +4.2 to +6.5% | -7.3 to -9.1% |

The third chat set gains next to nothing in the model (-0.1 to +0.3%). With caching off the same script gives chat +9.7 to +10.2% at 5% (timed +15.1%) and, for the long sets timed so far, +4.3 to +4.7% and +7.5 to +8.1% (timed +7.9 and +6.3%), so single sets can be 2 to 4 points off and chat more. Expected: each of the four timed means is within 3 points of its range, 60%. C1 to C9 stay and are judged as written.

**Added Dec 29, 2026, 06:08, after the session was cut.** Colab ended the session at about 06:06. Set 0 was complete. Of set 1 only the two runs with the 5% watermark existed, no default run, so no gain of set 1 was known. Cards differ by 2 to 4%, about as much as the gain, so a gain is only taken between runs of one set on one card: set 0 is kept ([rows](results_caching.jsonl)), set 1 is run again from the start in the next session, and its two finished runs are kept apart in results_caching_cut.jsonl and not judged. The same rule holds for any later cut.
