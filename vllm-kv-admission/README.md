# How much memory should vLLM hold back when it starts requests?

vLLM starts a request before it knows how long the answer will be. If memory runs out, it stops some requests and computes their tokens again. We compare its default with a small `--watermark` and with reserving each request's full `max_tokens` ([vllm#66680](https://github.com/vllm-project/vllm/pull/66680)).

**Short answer.** Look at `vllm:num_preemptions_total` and `vllm:num_requests_waiting` while the server is busy.
- **No preemptions, or only a few and no queue:** leave the default. A large margin can cost throughput. For scale: on our GPU, chat at 0.85 of capacity had 0 to 6 preemptions in 75 seconds, and at 1.4 times capacity 18 to 30.
- **Many preemptions and a queue, mixed answer lengths:** try `--watermark 0.02`, then `0.05` if preemptions continue. Time it with your own requests, and check the median first token, which can get worse.
- **The same, and your traffic hardly changes:** a lower `--max-num-seqs`, tuned to it, does about as well. In the one outside test we found that compared them (TorchTitan #5216, one seed) it gained 12% and a 3% watermark 11%. Timed on CPU servers with prefix caching on (112 runs), a limit of 24 gained 5.0% on chat and an untuned 5% watermark 4.4%; a limit of 32 gained 7.7% on long answers and 5% gained 8.1%. Chat's limit gained only 4.4% on long answers and delayed the mean first token there by 18%. One or two requests more or less change the result: 26 gained 1.8% on chat, and on equally long answers 23, 24 and 25 gained 8.6, 13.4 and 4.6% (5% gained 7.7%), with the mean first token 45 to 57% later ([results](gpu/cpu-timing/RESULTS-LIMITS-2.md)). With caching off, a limit tuned on chat fell 13 to 36% behind on short answers, depending on the assumed cost of a step ([request limits](RESULTS-CAP.md)).
- **Clients send large `max_tokens`:** do not reserve by them.

With prefix caching on, which is vLLM's default, the gain is smaller: in timed GPU bursts 2% gained 3.0% on long answers and 1.8% on chat, where zero is not ruled out (details below). Steady traffic with caching on is timed on a CPU server; on the GPU only the first of three request sets is done, which is too little to judge ([rows](gpu/prefix-caching/results_caching.jsonl)). Other people's measurements, for and against: [OUTSIDE-RESULTS.md](OUTSIDE-RESULTS.md).

**Try it on your own load, without a GPU.** Put your requests in a CSV file (`arrival_s,prompt_tokens,output_tokens`) and give the cache size that vLLM logs at start-up:
```
SETUP_ONLY=1 bash run.sh      # once: fetches vLLM's scheduler, about 1 GB; needs git and uv
work/venv/bin/python try_your_load.py example_load.csv --cache-tokens 32768
```
Tried from a fresh copy on Linux (x86 and ARM: about a minute with the set-up) and on a Mac. It runs vLLM's real scheduler with 0, 2, 5 and 10% held back and prints stops, repeated work and modelled speed, also under two other cost assumptions. Stops and steps match all 24 earlier runs it was compared with. Speed is a rough model: for 5% in timed GPU bursts it gives +6.2% on chat (measured +6.4%) and +4.5% on long answers (measured +5.5%). Since Dec 29, 2026 it uses recorded GPU step times and counts the cost of cached context; with caching on, against 36 timed GPU bursts, 5% gives +1.5% on chat (measured +1.2%) and +1.8% on long answers (+2.5%), 2% gives +2.3% (+1.8%) and +2.8% (+3.0%); stops and steps are equal in all 18 cases. It misses that a watermark delayed the median first token on long answers there ([check](gpu/prefix-caching/TOOL-CHECK.md)).

| Test, one Tesla T4, 1.5B model | Watermark | Full, exact limit | Full, loose limit |
|---|---|---|---|
| Burst, long answers ([results](RESULTS-GPU.md)) | 5%: +5.5% tokens/s | -8.5% | -25.6% |
| Burst, chat lengths ([results](RESULTS-GPU-TRACE.md)) | 5%: +6.4% | +3.6% | -5.6% |
| Steady arrivals, chat, 0.85 of capacity ([results](gpu/steady/RESULTS-CHAT.md)) | 5%: no measurable change | no measurable change | not run |
| Steady arrivals, chat, 1.4 times capacity | 2%: +15.4% (95% interval 3.2 to 27.7%) | +13.5% (-1.2 to 28.2%) | not run |

**These runs had prefix caching off, and vLLM turns it on by default.** The same bursts timed on a T4 with caching on, 36 runs in two passes: a 2% watermark gained 3.0% on long answers (95% interval over the three request sets 2.2 to 3.8) and 1.8% on chat (-2.8 to 6.4), a 5% watermark 2.5% (1.5 to 3.6) and 1.2% (-1.6 to 4.0). Every mean was above zero in both passes, but three sets do not settle chat. It has a price: on long answers the median first token came later (14.6 s by default, 16.6 with 2%, 18.0 with 5%), and on chat 2% lengthened the longest pause from 3.4 to 4.0 s. All five published predictions held, and stops, steps and scheduled tokens matched the replay in all 36 runs ([results](gpu/prefix-caching/bursts/RESULTS.md)). Full reservation with caching on is only modelled: it loses on long answers and shows no gain on chat ([details](gpu/prefix-caching/STAIRS.md)).

**With prefix caching on, timed on a CPU server** (vLLM's CPU build, 0.5B model, bursts, 24 jobs): the 5% watermark gained 3.8% on chat and 7.8% on long answers, against 13.4 and 14.7% with caching off. The replay had the same stops, steps and token counts in all 96 runs. A time model fitted only with caching off gave 3.9 and 8.5%. Under steady overload (another 24 jobs, three request sets) it gained 5.3% on chat and 9.0% on long answers with caching on, 15.1 and 18.4% with it off; the published prediction was 5.9, 10.3, 16.4 and 19.5%. The sizes are for that machine, not for a GPU ([bursts](gpu/cpu-timing/RESULTS.md), [steady](gpu/cpu-timing/RESULTS-STEADY.md)). A 2% watermark, also with caching on, gained 3.2% on chat and 6.7% on long answers in bursts, close to 5% (3.7 and 8.6%) in the same 24 jobs ([results](gpu/cpu-timing/RESULTS-DEFAULT.md)). Measuring with caching off is common: of 88 vLLM speed claims in a random sample, 35 had it off, 21 on, 1 both, and 31 did not say ([count](defaults-audit/RESULTS.md)).

Counting scheduler steps instead of seconds gives a different, wrong order. More CPU rounds: [RESULTS-2](RESULTS-2.md), [request limits](RESULTS-CAP.md), [public traces](RESULTS-TRACE.md). Steady arrivals with long answers are not finished yet. The scheduler of release 0.36.0 makes the same decisions as the version timed here in all 16 steady chat runs replayed ([check](gpu/steady/release-0.36.0/README.md)).

# First round: loose max_tokens, CPU only

Run 2026-12-26 on CPU with vLLM's real scheduler, for [vllm#66680](https://github.com/vllm-project/vllm/pull/66680).

## Verdict
It adds data on loose `max_tokens` to PR #66680.
1. Reserving prompt + max_tokens stops all preemption, but at a loose cap it leaves most of the pool idle. In a burst at 16x it produces 77% (short) and 90% (heavy) fewer output tokens per step than the default.
2. **New to the thread:** an exact cap does not fix this when lengths vary. Heavy-tailed outputs still cost 30% of tokens per step, with 34% of blocks free while requests wait. The PR docs advise the flag when max_tokens is close to the real length; that is not enough on its own.
3. A watermark of 0.05 removes 93-100% of the recomputation at a cost of 0-4% of tokens per step (cell means), and does not depend on the cap.
4. The exception is equal-length requests, the case the PR targets. There the watermark still recomputes 30% and the flag 0.

This round has no GPU timing. Later runs on a T4 do: see RESULTS-GPU.md and RESULTS-GPU-TRACE.md. Records, one line per step for every run, and the scripts that rebuild the tables are in gpu/ (`make_tables.py` and `time_split.py` need numpy).

## Was data still wanted? Yes, checked Dec 26
- #64460 is open and unassigned, with no maintainer answer. under-stand owns the fix, PR #66680 (open, review required). It has one unanswered review comment, on sliding-window models; that path is not used here.
- Every GPU result in the threads uses max_tokens = real output. The loose case was argued only with arithmetic (hello-peter-tang, Nov 8).
- njhill, who wrote the watermark, also merged #75724 (admission accounting) on Dec 22. The PR head tested here includes #75724, but is over 230 commits behind main.
- vLLM's AI rules cover PRs: a human must understand and defend the work, and AI use must be disclosed.

## What ran
- PR head 9766401f19, unmodified `Scheduler` and `KVCacheManager`, built with the repo's `create_scheduler` test helper.
- Added here: the fake model output, the arrival loop, setting the watermark after construction (the helper pins it to 0), and one overridden method for the fraction rule.
- 1,000 runs: 5 rules, 5 cap settings, 2 length mixes, 2 arrival patterns, 5 seeds, prefix caching off and on.

## Gate: passed after one fix
All six of ukisaru's A10G counts match exactly: 0, 60, 56, 4, 44, and 0 with the reservation.
The first try failed, with every nonzero count 4 times too low. Their `run_case.py` counts one warm-up plus three timed generations, so I multiply by 4. That used the one allowed fix. My steps per generation are 2-3% lower than theirs where I compared (895 against 909, 768 against 790); I did not find out why.

## Main table: burst, prefix caching off
Mean of 5 seeds. All seeds agree in sign for every difference shown.

| Rule, cap | Preemptions, short / heavy | Recomputed % | Blocks free % while waiting | Tokens per step vs default | Computed tokens vs default | Mean wait, steps |
|---|---|---|---|---|---|---|
| default | 74 / 398 | 11.8 / 41.8 | 0.9 / 0.8 | - | - | 525 / 3078 |
| watermark 0.02 | 7 / 104 | 1.1 / 11.4 | 2.5 / 1.7 | -1.5 / -0.7% | -10 / -21% | 535 / 3120 |
| watermark 0.05 | 4 / 18 | 0.6 / 2.1 | 5.4 / 4.1 | -4.2 / -2.4% | -10 / -28% | 553 / 3218 |
| full, 1x | 0 / 0 | 0 / 0 | 12 / 34 | -10 / -30% | -11 / -30% | 600 / 4994 |
| full, 4x | 0 / 0 | 0 / 0 | 44 / 64 | -41 / -60% | -11 / -30% | 986 / 9849 |
| full, 16x | 0 / 0 | 0 / 0 | 78 / 91 | -77 / -90% | -11 / -30% | 2669 / 40819 |
| fraction 0.25, 1x | 17 / 47 | 2.8 / 5.3 | 1.5 / 3.3 | -0.5 / -2.0% | -8 / -26% | 530 / 3191 |
| fraction 0.25, 4x | 0 / 0 | 0 / 0 | 11 / 19 | -9 / -15% | -11 / -30% | 592 / 3963 |
| fraction 0.25, 16x | 0 / 0 | 0 / 0 | 44 / 64 | -41 / -60% | -11 / -30% | 986 / 9849 |

- Fraction at 16x equals full at 4x by construction (0.25 x 16 = 4).
- **Steady arrivals:** the watermarks cost at most 0.3% of tokens per step on average, and not in every seed. Full at 16x never keeps up (-73% and -88%).
- **Prefix caching on:** preemptions and tokens per step are the same. Recomputation under the default drops to 4.5% and 25.6%, so every rule has less to save.
- Spread for every cell is in tables.md, with p99 waits and the "own" caps.

## Predictions
| | Result |
|---|---|
| P1 cap does not affect default or watermark | **HELD**, asserted run by run |
| P2 full never preempts | **HELD** |
| P3 full at 1x within 10% of default | **MISSED**: heavy -30%; short -10.0%, on the line |
| P4 full at 16x collapses | **HELD**: 23% and 10% of default, 78% and 91% free |
| P5 watermark 0.05 cuts recomputation 50%, costs under 5% | **HELD**: cell means 87-100% with caching on or off, cost at most 4.2% |
| P6 watermark 0.02 cuts it 25% | **HELD**: worst seed 58% |
| P7 fraction keeps 95% at 4x, loses 30% at 16x | **MISSED**: keeps 91% and 85% at 4x; the 16x part held |
| P8 full at 16x waits 10 times longer, steady | **HELD**: at least 207 times |

No kill rule stopped the work. The ledger and block count balanced in every run.

## Post-hoc: 120 equal requests, 400 + 1000 (the shape in #64460)
One deterministic run, added after the grid to be fair to the PR. Full table in fixed.md.

| Rule, 1x | Recomputed % | Tokens per step |
|---|---|---|
| default | 58.4 | 32.5 |
| watermark 0.05 | 30.0 | 32.4 |
| full | 0 | 20.0 |

## What cannot be concluded without a GPU
- **Speed.** Smaller batches make each step faster, so -30% tokens per step is not -30% throughput. ukisaru measured a small gain from the reservation on A10G, with outputs very short next to prompts.
- Two extremes (post-hoc). If every step takes the same time, read the tokens-per-step column. If time follows computed tokens, read the next one: watermark 0.05 and full at 1x are then close (-28% and -30% heavy). The truth depends on the model and GPU.
- Latency between tokens, and real waiting time in seconds.

## Reproduction
`bash run.sh` in a fresh folder cloned, installed and reran everything on this Mac in about 7 minutes; tables.md, fixed.md and gate.log came out identical. On December 28, 2026, it also ran from a fresh copy on GitHub's 4-core Ubuntu 24.04 machines, x86 and ARM, in 19 and 9 minutes: tables.md and fixed.md came out identical and the check passed. The prefix-caching study (`gpu/prefix-caching/caching.py`) printed its published table on both. It needs git, uv and about 1 GB.

## Other limits
- One pool size, one prompt mix, one load level (0.9) for steady arrivals. Synthetic lengths.
- Sync scheduler, full attention, no speculation, no connector.
- Bursts include the final drain, which lowers tokens per step for every rule.
- Watermark 0.02 and 0.05 were fixed before the run, but chosen knowing #44594 and our earlier simulation, which it agrees with.
- With both of vLLM's defaults on, prefix caching and asynchronous scheduling: 0.02 gained 1.8 to 2.3% on chat and 3.1 to 4.6% on long answers in 36 replayed bursts each, modelled time, range over three forms of the model ([gpu/async](gpu/async/RESULTS.md)).
- Equal requests with short answers (the load of vLLM #77219): 0.02 makes the same choices as a reservation; with prefix caching on, neither gains on average ([gpu/equal-lengths](gpu/equal-lengths/RESULTS.md)).
- 2% timed with requests that keep arriving at 1.2 times capacity, caching on, CPU server, 12 request sets per workload: +5.0% on long answers (95% interval 2.9 to 7.1) and +3.0% on chat (1.6 to 4.4) ([gpu/around-capacity/timed](gpu/around-capacity/timed/RESULTS.md)).
- What it costs a server that is not overloaded: in a replay with prefix caching on and modelled time (36 request sets per workload, 0.85 to 1.2 times capacity), 0.02 cost no throughput on average. At capacity it delayed the mean first token of long answers by 5% (0.01 s), and 0.05 by 17 to 20%; on chat neither did ([results](gpu/around-capacity/HELD.md), with the full step costs since Dec 29).
- Not every load gains. An independent test on two RTX 4090s with long prompts and 1 to 15 preemptions per run ([llm-d router #5760](https://github.com/llm-d/llm-d-router/issues/5760)) measured -5.3 to +1.1% output tok/s with a watermark of 0.1. We replayed that load without a GPU, with modelled time ([results](gpu/long-prompts/RESULTS.md)): 0.1 lost 3.6% and 0.02 showed no measurable change. The author then ran 0.02 on the two cards with a related load: [preemptions went from 33 to 0, throughput from 437 to 435 tok/s](https://github.com/llm-d/llm-d-router/issues/5760#issuecomment-8181705874), and first tokens came no sooner (the longest wait rose from 52.8 to 57.7 s). All outside tests we found, for and against: [OUTSIDE-RESULTS.md](OUTSIDE-RESULTS.md).


The CPU rounds are 2,186 runs, 1,045 of them different: the default and the watermark ignore `max_tokens`, and some rounds repeat cells ([count_runs.py](count_runs.py)).

Run: `bash run.sh` (needs git and uv, about 1 GB of disk and 7 minutes on an M4). Written with an AI assistant, which also ran the tests.
