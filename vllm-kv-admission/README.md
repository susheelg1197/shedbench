# How much memory should vLLM hold back when it starts requests?

vLLM starts a request before it knows how long the answer will be. If memory runs out, it stops some requests and computes their tokens again. We timed its default against holding a little memory back (`--watermark`), and against reserving each request's full `max_tokens` ([vllm#66680](https://github.com/vllm-project/vllm/pull/66680)).

## Short answer

Look at `vllm:num_preemptions_total` and `vllm:num_requests_waiting` while the server is busy.
- **No preemptions, or only a few:** leave the default.
- **Repeated preemptions, mixed answer lengths, with or without a queue** (chat at capacity, caching off: 11 preemptions in 75 seconds, no queue, and 5% gained 4.1% in a single pair of runs)**:** try `--watermark 0.02`, then `0.05` if preemptions continue. Time it with your own requests, and check the median first token, which can get worse.
- **The same, and your traffic hardly changes:** a lower `--max-num-seqs`, tuned to it, does about as well, but one or two requests more or less can change the result ([timed](gpu/cpu-timing/RESULTS-LIMITS-2.md)).
- **Clients send large `max_tokens`:** do not reserve by them.

## What we measured

Output tokens per second against vLLM's default (watermark 0). The first five rows have prefix caching on, as vLLM ships. An empty cell was not part of that test.

| Test | Prefix caching | Chat, 2% | Chat, 5% | Long answers, 2% | Long answers, 5% |
|---|---|---|---|---|---|
| GPU, bursts, 36 runs ([results](gpu/prefix-caching/bursts/RESULTS.md)) | **on** | +1.8% (zero not ruled out) | +1.2% (zero not ruled out) | +3.0% | +2.5% |
| CPU server, bursts ([results](gpu/cpu-timing/RESULTS-DEFAULT.md), [an earlier round](gpu/cpu-timing/RESULTS.md) agrees) | **on** | +3.2% | +3.7% | +6.7% | +8.6% |
| CPU server, steady overload, the settings `vllm serve` uses there, eight request sets ([results](gpu/cpu-timing/results-shipped/README.md); earlier rounds with other settings: [5%](gpu/cpu-timing/RESULTS-STEADY.md), [2%](gpu/cpu-timing/results-block/README.md)) | **on** | +3.4% (1.9 to 4.9%) | +3.2% (1.7 to 4.7%) | +7.7% (4.2 to 11.2%) | +9.9% (7.7 to 12.2%) |
| CPU server, steady at 1.2 times capacity† ([results](gpu/around-capacity/timed/RESULTS.md)) | **on** | +3.0% | +3.1% | +5.0% | +6.4% |
| CPU server that only writes answers, prompts delivered ready-made, bursts ([results](gpu/decode-only/RESULTS.md); with caching off +26.2% and +19.9%) | **on** | | +9.0% | | +12.7% |
| GPU, bursts ([chat](RESULTS-GPU-TRACE.md), [long](RESULTS-GPU.md)) | off | | +6.4% | | +5.5% |
| GPU, steady chat at 1.4 times capacity ([results](gpu/steady/RESULTS-CHAT.md)) | off | +15.4% (3.2 to 27.7%), probably high* | +15.1% (zero not ruled out) | | |
| GPU, steady chat at 0.85 of capacity ([results](gpu/steady/RESULTS-CHAT.md)) | off | | no measurable change | | |

\* These three request sets are favourable ones. In a replay with modelled times the 2% gain is 17.6% on them and 11.0% over eight sets ([table](gpu/prefix-caching/BLOCK-SIZE.md)). The bursts and the long answers do not show this ([twelve other sets](gpu/prefix-caching/STAIRS.md)).

† Capacity is what the default setting carries with caching off. With caching on it carries more, so the overload is milder than the number says.

- **The price.** In the GPU bursts with caching on, the median first token on long answers came after 14.6 s by default, 16.6 s with 2% and 18.0 s with 5%, on average. With 5% it came later in all three request sets (0.9 to 7.0 s), with 2% only in one (7.0 s). On chat, 2% lengthened the longest pause from 3.4 to 4.0 s.
- **Reserving the full `max_tokens`**, GPU bursts, caching off: 5.6% slower on chat and 25.6% slower on long answers when the limit is loose.
- **A request limit that is a little too high, plus 5%**, CPU server, caching on: the 5% added 4.8% on long answers and 1.6% on chat (zero not ruled out) to the limit alone; both together did about as well as 5% alone ([96 runs](gpu/cpu-timing/RESULTS-BOTH.md)).
- **Counting scheduler steps instead of seconds** ranks the settings in a different, wrong order.

GPU: one Tesla T4 with a 1.5B model. CPU server: vLLM's CPU build with a 0.5B model; its sizes do not carry over to a GPU.

## Try it on your own load, without a GPU

Put your requests in a CSV file (`arrival_s,prompt_tokens,output_tokens`) and give the cache size that vLLM logs at start-up:
```
SETUP_ONLY=1 bash run.sh      # once: fetches vLLM's scheduler, about 1 GB; needs git and uv
work/venv/bin/python try_your_load.py example_load.csv --cache-tokens 32768
```
It runs vLLM's real scheduler with 0, 2, 5 and 10% held back and prints stops, repeated work and modelled speed. Against the 36 GPU bursts with caching on, its stops and steps are equal in all 18 cases. Speed is a rough model: +1.5% on chat and +1.8% on long answers for 5%, where the GPU gave +1.2% and +2.5%. It misses that a watermark delayed the median first token on long answers ([check](gpu/prefix-caching/TOOL-CHECK.md)).

## What this does not show

- One small model and one older GPU. A cache made small on purpose creates the shortage that larger models meet.
- Two settings of our GPU runs are not vLLM's defaults: blocks of 16 tokens (default 64 since November 2026) and 8,192 tokens per step (2,048 on cards below 70 GB). In a replay, each default hardly changed bursts; in steady chat overload with caching on, over eight request sets, the 2% watermark gained 1.6 and 1.2% instead of 2.1%, a difference within the noise ([block size](gpu/prefix-caching/BLOCK-SIZE.md), [tokens per step](gpu/prefix-caching/TOKENS-PER-STEP.md)).
- Steady traffic on the GPU with caching on: only the first of three request sets is done, which is too little to judge ([rows](gpu/prefix-caching/results_caching.jsonl)).
- Not every load gains. Other people's measurements, for and against, are in [OUTSIDE-RESULTS.md](OUTSIDE-RESULTS.md). Which values public setups use, vLLM's own recipes among them: [PUBLIC-SETTINGS.md](PUBLIC-SETTINGS.md).

## More

- [DETAILS.md](DETAILS.md): intervals, predictions against results, request limits, how common it is to measure with caching off
- [RESULTS-1.md](RESULTS-1.md): the first round for vllm#66680, on the scheduler alone, with further limits and how to reproduce it
- [RESULTS-2](RESULTS-2.md), [request limits](RESULTS-CAP.md), [public traces](RESULTS-TRACE.md): more rounds on the scheduler alone

Run the first round: `bash run.sh` (needs git and uv, about 1 GB of disk and 7 minutes on an M4). Written with an AI assistant, which also ran the tests.
