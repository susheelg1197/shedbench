# The same requests with prefix caching on

**Replaced on Dec 29, 2026 by [STAIRS.md](STAIRS.md)**, which reads the time of each step off the GPU's own records. **Timed on the GPU since:** in bursts with caching on a 5% watermark gained 2.5% on long answers and 1.2% on chat ([results](bursts/RESULTS.md)); steady traffic is being timed.

The GPU runs up to Dec 28 had prefix caching off. vLLM turns it on by default, so this replays the same requests both ways through vLLM's real scheduler (9766401f19) on a CPU. **Seconds are modelled**, with constants fitted to the GPU runs with caching off. They leave out the cost of looking up blocks.

**Result.** Stops hardly change, but a stopped request finds part of its blocks again, so there is less to save.

| Modelled tokens/s against the default, mean of 3 | Caching off | Caching on |
|---|---|---|
| Burst, long answers: watermark 5% | +3.9% | +1.7% |
| Burst, chat: watermark 5% | +6.1% | +1.4% |
| Steady, long answers, 1.4 times capacity: watermark 5% | +5.5% | +2.9% |
| Steady, chat, 1.4 times capacity: watermark 5% | +9.6% | +2.2% |
| Burst, chat: full reservation, exact limit | +4.1% | -0.6% |
| Steady, chat, 1.4 times capacity: full reservation, exact limit | +7.5% | +0.3% |

The default's repeated work in the bursts falls from 35.0 to 21.0% (long) and from 17.0 to 6.0% (chat). On the GPU, with caching off, steady chat gained 15.1%, more than the 9.6% modelled here, so the model may be too low for that case.

**Predictions** ([file](PREDICTIONS.md), written before each part): P1, P3, P4, P5, Q1, Q2 and Q3 held. P2 missed: on chat the default repeats 35% as much work as with caching off, not at least half.

With 2,048 tokens per step instead of 8,192, a first model moved the gains by at most 0.4 points. A second one, using recorded step times, agreed for bursts and long answers, but in steady chat overload with caching on the 2% watermark's gain fell from 4.2 to 2.0% on the first three request sets; over eight sets it was 2.1 against 1.2%, within the noise ([details](BLOCK-SIZE.md)) ([both tables](TOKENS-PER-STEP.md)). All tables: [bursts](table.md), [steady](steady_table.md). Run, from `vllm-kv-admission` after `run.sh`: `work/venv/bin/python gpu/prefix-caching/caching.py work/src OUT.json`. For steady traffic: `CACHING=1 STEADY=$PWD/gpu/steady work/venv/bin/python gpu/prefix-caching/steady_caching.py work/src $PWD OUT.json chat:above:default:0 ...`

In bursts of 256 requests on pools of 16,384 to 65,536 tokens the 5% watermark gains 1.2 to 3.2% with caching on ([table](POOL-SIZES.md)).

The time model runs low against the GPU. Matched to it, the gains with caching on are 1.5 to 4.9% ([check](SENSITIVITY.md)).

With a shared start of the prompt the modelled gain is 2 to 8%, or zero where the burst then fits in memory; over cache sizes from 16,384 to 65,536 tokens it is 1 to 5% ([table](HELD-MORE.md), Dec 29; [first version](SHARED-PROMPTS.md)).

Limits: synchronous scheduling.

**Checked on a newer version (Dec 28, 2026).** vLLM #66680, which the "full" rows use, changed how it counts shared blocks (472fc08515). The change is for sliding-window models. On this full-attention model the 60 replays of caching.py and the 72 of shared_prompts.py came out identical.
