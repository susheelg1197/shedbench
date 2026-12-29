# Equal-length requests and a small watermark: predictions
Written December 28, 2026, 21:14 (US Eastern), before any run with a watermark on this load.

**Why.** In [vLLM #77219](https://github.com/vllm-project/vllm/issues/77219) ukisaru gave the KV cache 0.4 GiB more on an A10G and serving got 3.7% slower: one more request was admitted than could finish, with 44 preemptions. A reservation at admission turned the same memory into a gain. We had named that report as a case that a watermark does not fix. Nobody had tested it.

**What runs.** vLLM's scheduler with asynchronous scheduling, no model. Their load: 156 requests at once, 2,048 prompt and 64 answer tokens. Their two cache sizes, then 101 sizes from 1,600 to 2,400 blocks, each with the default, 2%, 5% and vLLM #66680's reservation; prefix caching off (as theirs) and on.

**Known before the start.** The replay gives exactly their steps (3,224, 3,160, 3,160), computed tokens and preemptions (4, 44, 0) in the three settings they published. In 196 to 244 of those steps a chunk of prompt falls one step earlier or later. Time is modelled with two constants from two of their measured settings; the third is a check.

| | Prediction | Confidence |
|---|---|---|
| E1 | At their larger cache (1,936 blocks), 2% has no preemption and the same steps and tokens as the reservation | 90% |
| E2 | At their stock cache (1,716), 2% changes nothing: the 4 preemptions stay | 88% |
| E3 | At the stock cache, 5% is slower than the default, because one request fewer runs | 80% |
| E4 | Over the 101 sizes, 2% removes at least 80% of the preemptions | 75% |
| E5 | Over the 101 sizes, 2% saves 0.5 to 2.5% of the modelled time on average | 65% |
| E6 | The reservation is better than 2% on average, by at most 0.5 points | 60% |
| E7 | 5% and 2% are within 0.5 points on average | 65% |
| E8 | With prefix caching on, 2% saves less than half as much as with it off | 65% |
