# A 2% watermark with requests that keep arriving, prefix caching on, timed: plan and predictions
Written December 28, 2026, 20:54 (US Eastern), before any of these runs.

**Why.** 2% is the value we would suggest as a default. With prefix caching on it was timed only in bursts ([results](../../cpu-timing/RESULTS-DEFAULT.md)). With steady arrivals only 5% was timed, on three request sets, two of them overlapping. This test uses 12 separate sets per workload, so the interval rests on 12 independent samples.

**Known before the start.** The replay near capacity ([results](../RESULTS.md)) says that a watermark's cost shows below overload. This machine cannot show that: at 1.0 times capacity a replay of 12 long-answer sets had no stop at all, and every setting gave the same schedule to within 0.01 s. So the test runs at 1.2, mild overload, and says nothing about a GPU's cost near capacity.

**What runs.** vLLM 0.36.0, CPU build, Qwen2.5-0.5B-Instruct, GitHub's 4-core Arm machines, prefix caching on. Random arrivals at 1.2 times the T4 capacity estimate, with all times stretched by 3.0 (chat) and 2.8 (long answers) as in the earlier test. Chat: 12 separate stretches of the 2023 Azure trace. Long answers: seeds 10 to 21. Each job runs the default, 2%, the default again and 5% on one machine, starting at another place of the cycle from set to set. 24 jobs, 96 runs.

**What the replay says** (expected.json, written by expect.py), mean of 12 sets: long answers +4.7% at 2% and +6.0% at 5%, mean first token 3.3 and 3.4 s sooner; chat +2.6% and +2.7%, 3.6 and 3.3 s sooner.

| | Prediction | Confidence |
|---|---|---|
| C1 | Long answers, 2%: mean gain in tokens per second between 2 and 8% | 75% |
| C2 | Long answers, 2%: 95% interval above zero | 80% |
| C3 | Chat, 2%: mean gain at least 1% | 78% |
| C4 | Chat, 2%: 95% interval above zero | 62% |
| C5 | 2% and 5% within 2 points of each other, both workloads | 72% |
| C6 | 2% makes the mean first token sooner on average, both workloads | 85% |
| C7 | The default against itself: mean difference at most 1.5%, both workloads | 85% |

**Consequences.** If C1 or C3 fails low, the proposal to vLLM says that a 2% default showed no clear gain under mild overload with caching on, next to the numbers that did. If C7 fails, the machine is too noisy and no size is claimed.
