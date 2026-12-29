# A server that only writes answers: timed on the CPU build

96 runs, vLLM 0.36.0, 4 cores (Neoverse-N2, Neoverse-V3). Plan and predictions, published before any of them: [PLAN.md](PLAN.md). One job is one row; its four runs share a machine.

**In short:** on this CPU a 5% watermark gains 26% on chat and 20% on long answers with prefix caching off, 9 and 13% with it on. That is more than on an ordinary server in all four cases, about twice as much on chat. The mean first token comes sooner in all four.

**Before you use these numbers:** this is a CPU, where reading a prompt again is expensive. With the step times of a T4 the same replay gives about 11.5% on chat and 5.7% on long answers with caching off, 3 to 5% with it on ([PLAN.md](PLAN.md)). That is modelled, not timed; a GPU test is planned. Prompts are ready at once here, without a network, and every request arrives at the start.

| Prefix caching | Workload | 5% watermark, gain | 95% interval (3 sets) | All 12 jobs | Modelled | Ordinary server, same bursts | Mean first token, default to 5% |
|---|---|---|---|---|---|---|---|
| off | chat | **+26.2%** | +20.9 to +31.4% | +20.4 to +36.4% | +26.6% | +13.4% | 54 to 41 s |
| off | long | **+19.9%** | +16.9 to +22.9% | +16.1 to +24.6% | +18.8% | +14.7% | 55 to 45 s |
| on | chat | **+9.0%** | +2.6 to +15.4% | +5.3 to +12.1% | +8.0% | +3.8% | 45 to 41 s |
| on | long | **+12.7%** | +9.0 to +16.5% | +6.9 to +16.9% | +11.3% | +7.8% | 50 to 45 s |

| | Prediction | Outcome |
|---|---|---|
| D1 | stops, steps and tokens equal the replay in every run | held |
| D2 | caching off: at least 20% on chat, 15% on long answers | held |
| D3 | caching on: at least 5% and 8% | held |
| D4 | larger than on the ordinary server in all four cells | held |
| D5 | within 3 points of the model in all four cells | held |

## Every job
| Set, repetition | Seconds: default off / 5% off / default on / 5% on | Gain off | Gain on |
|---|---|---|---|
| chat-0, 0 | 130 / 106 / 111 / 105 | +22.9% | +5.7% |
| chat-0, 1 | 120 / 98 / 103 / 98 | +22.8% | +5.3% |
| chat-0, 2 | 126 / 105 / 110 / 104 | +20.4% | +5.6% |
| chat-0, 3 | 105 / 82 / 88 / 82 | +29.2% | +7.9% |
| chat-1, 0 | 198 / 160 / 170 / 157 | +23.3% | +8.3% |
| chat-1, 1 | 163 / 120 / 135 / 120 | +36.4% | +11.8% |
| chat-1, 2 | 207 / 166 / 182 / 165 | +24.6% | +10.2% |
| chat-1, 3 | 197 / 155 / 169 / 154 | +27.4% | +9.7% |
| chat-2, 0 | 165 / 129 / 145 / 130 | +27.4% | +11.5% |
| chat-2, 1 | 163 / 127 / 142 / 127 | +28.8% | +12.1% |
| chat-2, 2 | 165 / 132 / 143 / 129 | +25.2% | +10.4% |
| chat-2, 3 | 174 / 139 / 152 / 138 | +25.6% | +10.0% |
| long-0, 0 | 260 / 214 / 246 / 213 | +21.7% | +15.2% |
| long-0, 1 | 309 / 261 / 295 / 262 | +18.4% | +12.3% |
| long-0, 2 | 300 / 257 / 288 / 255 | +16.8% | +13.2% |
| long-0, 3 | 259 / 211 / 247 / 211 | +23.0% | +16.9% |
| long-1, 0 | 258 / 220 / 242 / 220 | +17.3% | +10.4% |
| long-1, 1 | 253 / 217 / 242 / 213 | +16.9% | +13.6% |
| long-1, 2 | 252 / 217 / 238 / 216 | +16.1% | +10.3% |
| long-1, 3 | 203 / 164 / 188 / 163 | +24.4% | +14.9% |
| long-2, 0 | 324 / 277 / 300 / 280 | +17.1% | +6.9% |
| long-2, 1 | 241 / 194 / 222 / 194 | +24.6% | +14.7% |
| long-2, 2 | 306 / 257 / 285 / 261 | +19.2% | +9.2% |
| long-2, 3 | 262 / 212 / 242 / 210 | +23.3% | +15.2% |

## What the judge printed
```
96 runs planned, 96 there. Missing: none. Wrong lengths or token counts: none. Differ from the replay: none
jobs per processor: {'Neoverse-N2': 17, 'Neoverse-V3': 7}
caching off, chat: gain +26.2%, sets +23.8, +27.9, +26.7, 95% interval +20.9 to +31.4, pairs +20.4 to +36.4, modelled +26.6%, ordinary server +13.4%; mean first token 54 -> 41 s
caching off, long: gain +19.9%, sets +20.0, +18.7, +21.1, 95% interval +16.9 to +22.9, pairs +16.1 to +24.6, modelled +18.8%, ordinary server +14.7%; mean first token 55 -> 45 s
caching on, chat: gain +9.0%, sets +6.1, +10.0, +11.0, 95% interval +2.6 to +15.4, pairs +5.3 to +12.1, modelled +8.0%, ordinary server +3.8%; mean first token 45 -> 41 s
caching on, long: gain +12.7%, sets +14.4, +12.3, +11.5, 95% interval +9.0 to +16.5, pairs +6.9 to +16.9, modelled +11.3%, ordinary server +7.8%; mean first token 50 -> 45 s
D1 HELD | D2 HELD | D3 HELD | D4 HELD | D5 HELD
```
Rows: [results/decode.jsonl](results/decode.jsonl). Check: `python judge_decode.py results/decode.jsonl`
