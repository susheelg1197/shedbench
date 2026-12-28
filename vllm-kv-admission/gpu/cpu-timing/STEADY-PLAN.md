# Steady overload on the CPU machine, prefix caching off and on: plan
Written 2026-12-28 13:15. The burst jobs are running; none of their results has been seen. Used if the free GPU is refused again on Dec 28 at 5 PM; if a GPU comes, its runs answer the question better and these become a second check.

**Question.** With requests that keep arriving at 1.4 times what the default can carry, does the 5% watermark still serve more tokens when prefix caching is on? This is the case behind the article's largest number (+15.1% on the T4 with caching off), and with caching on it is only modelled (+2 to 5%, single sets from -2 to +12%).

**Runs.** Same requests and arrival pattern as on the T4 (../steady, load "above", sets 0 to 2; two of the three chat sets overlap). A CPU machine is slower, so every time (arrivals, warm-up, window, grace) is multiplied by one factor per workload. Rule for the factor, fixed now: the default's burst seconds with caching off on the CPU, divided by the T4's burst seconds for the same three sets, mean over sets and repetitions, rounded to one decimal. Then the default is offered about 1.4 times what it can carry, as on the T4. Default and 5% watermark, caching off and on, four starts of the cycle, chat first; long answers if time allows.

**Before the runs start** the scheduler is replayed with a clock fitted to the CPU burst runs, and its gains for these very cases are published here as the prediction.

**What will be reported, whatever comes out:** each run's gain, the mean per setting, the replay's prediction beside it, and the three-run T4 numbers with caching off.

**Fixed consequences for the article** (CPU numbers never replace T4 numbers)
- Caching on, mean gain above 1% and at least 9 of 12 pairs above zero: the article may say that a smaller gain with caching on was also timed, on a CPU server.
- Mean gain below 1%: the article says that on a CPU server the gain disappeared with caching on, in the key points too, and recommends the watermark only where caching is off or a timed test shows a gain.
- Anything between: all numbers are printed, and the text says that they do not settle it.
- If caching off does not show a gain either, the CPU machine does not reproduce the T4 case, and that is what gets reported.

**Changed 2026-12-28 14:44, before any steady result was read, after an independent review of the judging code.** (1) Chat and long answers are judged apart, each with its own sentence in the article; if they disagree, the key points say so. (2) The 1% bar also holds with caching off: below it, this machine does not show the T4 case and nothing is concluded for that workload. (3) A prediction that already failed is reported as failed, even if a run is missing. (4) The results page says that repetitions are not independent samples, that chat sets 1 and 2 overlap, and that with caching on the same arrivals are a milder overload. No probability was changed.
