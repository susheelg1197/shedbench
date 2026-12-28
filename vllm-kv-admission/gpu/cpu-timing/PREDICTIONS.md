# Timed bursts on a CPU server, prefix caching off and on
Written 2026-12-28 12:50, after starting a small trial on made-up requests and before any run of the cases below.

**Why.** The article's result with prefix caching on is modelled, not timed, because free GPU time ran out. vLLM also runs on CPUs. In a burst everything arrives at the start, so the scheduler makes the same decisions on any machine; only the seconds differ. This test can therefore check two things: that the replay is right with caching on in a real engine (so far compared only with caching off), and that a time model fitted with caching off predicts the seconds with caching on.

**What it cannot show.** How large the gain is on a GPU. On a CPU a step costs almost in proportion to its tokens, so repeated tokens weigh more and extra steps weigh less than on the T4. The gain should be larger here in both modes. CPU numbers will not replace the T4's in the advice.

**Runs.** vLLM 0.36.0, CPU build; Qwen2.5-0.5B-Instruct; GitHub's free 4-core ARM Linux machines (Neoverse-N2). Request sets, cache size (32,768 tokens) and limits as in the timed T4 bursts: long answers and chat, sets 0 to 2. Four settings (default and 5% watermark, caching off and on), one after another on the same machine, each in its own engine; order rotated between repetitions. Compared only within one machine. At least two repetitions per set.

| | Prediction | Probability |
|---|---|---|
| K1 | With caching on, stops, steps and scheduled tokens equal the replay in every run | 80% |
| K2 | With caching off they equal it too | 90% |
| K3 | Caching off: the 5% watermark is faster than the default in every pair, on both workloads | 90% |
| K4 | Caching on: its mean gain is smaller than with caching off, on both workloads | 92% |
| K5 | Caching on: its mean gain is still above zero on both workloads | 80% |
| K6 | A model with three costs (step, one-token parts, other tokens), fitted only on a machine's caching-off runs, gives the caching-on seconds within 5% in at least 9 of 10 runs | 65% |
| K7 | That model gives the mean gain with caching on within 2 points of the timed one, on both workloads | 65% |

**Changed at 12:55, before any run of a case.** The first trial did not start: the CPU backend accepts only blocks of a multiple of 32 tokens. So the cache is 1,024 blocks of 32, the same number of tokens, and the replay was run again at that block size (cases.json, `expected`; the counts for 16-token blocks came out as before). No prediction was changed.

**Seen before the runs (13:05).** The second trial worked: 24 made-up requests of 300 prompt and 200 to 430 answer tokens in a cache of 8,192 tokens, one run per setting. The 5% watermark was 2.5% faster with caching off and 1.6% with it on; single runs, no weight. ARM machines were chosen because they finished first and there is one CPU type. No prediction was changed.

**Fixed consequences**
- K1 fails: every number with caching on in the article is wrong or unproven; find the cause before anything else.
- K6 or K7 fails: the article says the time model did not carry over from caching off to on, on a CPU, and "1 to 5%" gets a wider range or is removed.
- K1, K6 and K7 hold: the article may say that the replay was checked in a real engine with caching on and that the same method predicted timed seconds on a CPU server. The 1 to 5% for the T4 stays "modelled".
- K3 fails: report it; the T4 result stands for the T4 only.
- A run counts only if all answer lengths and token counts agree. Slow or broken machines are named, not hidden. A pair is dropped only for a crash or a wrong count, never for its time.

**Note, 2026-12-28 13:11.** The same small trial on GitHub's x86 machine (AMD EPYC 7763) had not finished its first run after 15 minutes and was stopped; no numbers came from it.

**Changed 2026-12-28 13:13, while the first 12 jobs were running and before any of their results was seen, after an independent review of the design.**
- *Two more repetitions* (12 more jobs). In repetitions 0 and 1 the runs with caching on always came just before those with caching off, so a machine that slows down over time would tilt the comparison. Repetitions 2 and 3 start the same cycle at the other two places. Over the four, every setting runs once in every place. The verdicts use all four.
- *judge.py*: K1 and K2 now count every planned run, so a run with a wrong count cannot drop out unseen. Missing runs are listed, and a verdict that lacks runs says "not judged". The time model is fitted with weights from the fitted, not the measured, step time; the old weights made it read low on noisy steps. A repeated run stops the judge. test_judge.py checks these on made-up runs.
- *If a replay count differs*, K4 to K7 are not used until the cause is known.
- *K6 is weaker than it looks.* For the 5% watermark the work with caching on and off is the same in five of the six sets, so half of its runs test repeatability only. The default's runs are reported apart, beside the simple guess "as slow as with caching off". K7 is reported beside the guesses "no gain" and "the same gain as with caching off".
- *Wording.* The model is refitted for each job on its caching-off runs, step by step. The T4 model was fitted to whole-run totals. So if K6 and K7 hold, the article says "a three-cost model fitted on the same machine", not "the same method".
- The probabilities were not changed.
