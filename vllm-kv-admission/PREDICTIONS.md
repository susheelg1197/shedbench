# Predictions: vLLM KV admission rules when max_tokens is far above real output

Written Sat Dec 26 03:27:33 EST 2026, before any scheduler run. Only imports had been tested.

## Is data still wanted? Yes
- #64460 is open, unassigned, with no maintainer reply. PR #66680 (under-stand) owns the fix: open, review required, last push Dec 25.
- The PR text and hello-peter-tang (Nov 8) say reserving max_tokens may idle the pool when the cap is loose. That is arithmetic only. All GPU data in the threads (ukisaru, under-stand) uses max_tokens = real output.
- RFC #68546 (LinzeShi) lists "output-cap slack" in Phase A and names fractional reservation as an alternative. No slack results are posted.

## Setup
- Code: PR #66680 head 9766401f19d27a9c68d407d1f6bd1e732f5e9004. Real `Scheduler`, `KVCacheManager` and `tests/v1/core/utils.py::create_scheduler`. No model: a fake output returns one token per scheduled request and EOS at the drawn length.
- Pool 2048 blocks of 16 (32,768 tokens, as in #64460), max_num_seqs 256, budget 8192 tokens per step, max_model_len 16384, FCFS, sync scheduler, full attention, prefix caching off. Whole grid repeated with prefix caching on as a sensitivity.
- Rules: default (prompt only); watermark 0.02 and 0.05; full (PR flag); fraction = PR flag with `_lifecycle_main_tokens` overridden to prompt + ceil(0.25 * max_tokens).
- Lengths: prompt uniform 512 +/-20%. Short output: uniform 128 +/-50%. Heavy: lognormal sigma 1, scaled to mean 512 before truncation at 2048.
- Caps: 1x = each request's own output. 4x and 16x = one shared cap, 4 or 16 times the nominal mean (128 or 512). "own" variant (4x and 16x of each request's own output) reported separately: it leaks the true length to the fraction rule, so it is not the headline.
- Same requests for every rule and cap at a given seed. 5 seeds, 512 requests.
- Burst: all at step 0. Steady: Poisson, 0.9 of pool / (time-average footprint) / mean output.
- Metrics: preemptions; recomputed tokens as % of needed tokens; % of blocks free while requests wait; output tokens per step; steps from arrival to first token.
- An effect counts only if all 5 paired seeds agree in sign.

## Gate, against ukisaru's published A10G counts (#68546, #77219)
156 requests at once, 2048 + 64 tokens, max_model_len 2176. Pool tokens -> preemptions:
25,392 -> 0; 25,280 -> 60; 27,408 -> 56; 27,456 -> 4; 30,976 -> 44; 30,976 with reservation -> 0 and 14 running.
Pass: zero or not zero is right on all six, and within 25% where the count is above 20.

## Predictions
- P1: default and watermark rows do not depend on the cap at all.
- P2: full has 0 preemptions in every cell.
- P3: burst, 1x: full is within 10% of default in tokens per step.
- P4: burst, 16x: full falls to at most 40% (short) and 20% (heavy) of default in tokens per step, with at least 60% of blocks free.
- P5: watermark 0.05 cuts recomputed tokens by at least 50% in every cell and loses under 5% tokens per step in burst.
- P6: watermark 0.02 cuts them by at least 25% in every cell.
- P7: fraction 0.25: at 4x at least 95% of default tokens per step in burst with 80% less recomputation; at 16x it loses at least 30%.
- P8: steady, 16x: mean wait under full is at least 10 times default.

## Kill rules
1. Gate fails after one harness fix: no comment.
2. Token ledger or block count does not balance: no comment.
3. Full at 16x keeps at least 90% of default tokens per step: the loose-cap worry is wrong. Report only that.
4. If the only finding is P2 to P4 (what the thread already derived), and no cap-independent rule cuts recomputation by at least 25% in both length mixes: no comment.
5. No setting changes after the first scored run. Extra runs are labelled post-hoc.
