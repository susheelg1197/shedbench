# How often does a vLLM speed claim say whether prefix caching was on?
Counted Dec 28, 2026. Plan and predictions were written before any pull request of the sample was read: [PLAN.md](PLAN.md).

991 merged pull requests (June 28 to December 27, 2026) have "[Perf]" in the title. 150 were drawn at random (`fetch.py`, seed 5). **88 give a measured before-and-after number** for tokens or requests per second, first-token time or time between tokens.

| Prefix caching in that measurement | Pull requests | Share |
|---|---|---|
| Off | 35 | 40% |
| On (the default) | 21 | 24% |
| Both | 1 | 1% |
| Not stated | 31 | 35% (95% interval 26 to 46) |

| | Prediction | Probability given | Outcome |
|---|---|---|---|
| A1 | At least 25 are kept | 85% | held (88) |
| A2 | "Not stated" is more than 60% | 85% | **failed (35%)** |
| A3 | "Off" is more common than "on" | 70% | held (35 against 21; 62%, interval 49 to 74) |

**What it means.** Most of these authors do say it, which we did not expect. Where they do, the default setting was more often switched off than used. That is a normal way to time a kernel. It means the number is not the gain that a server with default settings sees.

**What it does not mean.** "Not stated" is not a mistake: with random prompts the setting changes little. Most of these changes speed up one kernel and do not depend on caching. Only descriptions were read, not comments, pictures or linked pages.

**Coding.** Done by an AI system. A second, separate AI pass coded 40 without seeing the first answers: 30 of the kept and 10 of those left out. The two agreed on what to keep in 36 of 40, and on caching in 28 of 29. The four differences were settled by reading again, and one more left-out pull request was added. A later check by another AI pass found two more that the first count (86, published for half an hour) had missed; all left-out ones were then gone through again, tables included. The first plan was to read each kept description in full; in practice the first pass read extracts, and the second pass full texts (cut at 24,000 characters). No pull request is named here because the point is the habit, not the authors.
