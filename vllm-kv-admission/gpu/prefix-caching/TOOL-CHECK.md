# try_your_load.py against the timed GPU bursts with caching on
The tool's step times were fixed at 4:05 AM on Dec 29, 2026, before the first of these GPU runs (4:22 AM).

| Gain in tokens/s, mean of three sets | Tool | GPU |
|---|---|---|
| Chat, 2% | +2.3% | +1.8% |
| Chat, 5% | +1.5% | +1.2% |
| Long answers, 2% | +2.8% | +3.0% |
| Long answers, 5% | +1.8% | +2.5% |

Predictions, written after the GPU results were known and before the tool was run on them:
- T1 (99%): stops, steps and scheduled tokens equal the GPU's in all 18 cells (6 sets, 3 settings).
- T2 (70%): long answers, 5%: the tool is 0 to 2.5 points too high (GPU +2.5%).
- T3 (65%): chat, 5%: within 1.5 points of +1.2%. T4 (60%): chat, 2%: within 1.5 points of +1.8%.
- T5 (70%): tokens per second of the default within 8% of the GPU on every set.

Whatever comes out replaces the sentence "not checked against a GPU yet" in the tool and the README.

**Outcome.** T1 held for stops and steps (18 of 18); scheduled tokens were not compared, because the tool does not print them. T2 missed: the tool is 0.7 points too low, not too high. T3, T4 and T5 held (default 0.7 to 6.7% too fast).

**What it gets wrong.** On long answers the GPU's median first token went from 14.6 s to 16.6 s (2%) and 18.0 s (5%). The tool has 17.7, 17.7 and 19.8 s, so it does not show the delay at 2%.

A first run of the check fed the answer length as the prompt length and matched 0 of 18; it was corrected, and the tool itself was not changed.

Run, from `vllm-kv-admission` after `SETUP_ONLY=1 bash run.sh`: `work/venv/bin/python gpu/prefix-caching/tool_check.py .`

```
same stops and steps: 18 of 18
chat default tok/s, tool against GPU: ['342/340 (+0.7%)', '350/342 (+2.4%)', '333/325 (+2.3%)']
chat wm0.02 tool [1.5, 3.4, 2.0] mean +2.3 | GPU [-0.3, 3.3, 2.4] mean +1.8
chat wm0.05 tool [1.4, 0.9, 2.0] mean +1.5 | GPU [-0.0, 1.4, 2.2] mean +1.2
   median first token chat default tool 32.6 GPU 32.5
   median first token chat wm0.02 tool 31.4 GPU 31.8
   median first token chat wm0.05 tool 31.6 GPU 32.0
long default tok/s, tool against GPU: ['513/481 (+6.7%)', '530/510 (+4.0%)', '500/478 (+4.7%)']
long wm0.02 tool [2.8, 2.7, 2.9] mean +2.8 | GPU [2.7, 3.1, 3.2] mean +3.0
long wm0.05 tool [2.5, 1.2, 1.7] mean +1.8 | GPU [2.8, 2.0, 2.7] mean +2.5
   median first token long default tool 17.7 GPU 14.6
   median first token long wm0.02 tool 17.7 GPU 16.6
   median first token long wm0.05 tool 19.8 GPU 18.0
```
