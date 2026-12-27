
r = 0.003: limit tuned on conversation = 32

| Workload | best rule | default | watermark 0.02 | watermark 0.05 | tuned limit 32 |
|---|---|---|---|---|---|
| conv | wm0.02 | +3.4% | +0.0% | +1.5% | +3.1% |
| code | wm0.02 | +0.1% | +0.0% | +0.8% | +0.1% |
| heavy | wm0.02 | +3.9% | +0.0% | +0.1% | +4.6% |
| short | wm0.02 | +3.8% | +0.0% | +1.4% | +35.6% |
| equal | wm0.02 | +2.8% | +0.0% | +1.8% | +14.2% |

worst of first four: wm0.02 0.0, wm0.05 1.5, tuned 35.6, default 3.9
equal: best limit max64 beats wm0.05 by -0.7% | best fixed limit in hindsight over four: (3.9, 'max64')

r = 0.01: limit tuned on conversation = 24

| Workload | best rule | default | watermark 0.02 | watermark 0.05 | tuned limit 24 |
|---|---|---|---|---|---|
| conv | wm0.02 | +8.0% | +0.0% | +0.3% | +4.4% |
| code | wm0.02 | +0.6% | +0.0% | +0.3% | +0.6% |
| heavy | wm0.05 | +13.0% | +2.3% | +0.0% | +18.0% |
| short | wm0.02 | +7.2% | +0.0% | +0.5% | +31.9% |
| equal | wm0.05 | +8.4% | +1.0% | +0.0% | +19.8% |

worst of first four: wm0.02 2.3, wm0.05 0.5, tuned 31.9, default 13.0
equal: best limit max48 beats wm0.05 by -6.2% | best fixed limit in hindsight over four: (12.8, 'max48')

r = 0.03: limit tuned on conversation = 24

| Workload | best rule | default | watermark 0.02 | watermark 0.05 | tuned limit 24 |
|---|---|---|---|---|---|
| conv | wm0.05 | +12.4% | +0.7% | +0.0% | +3.0% |
| code | wm0.02 | +0.8% | +0.0% | +0.1% | +0.8% |
| heavy | wm0.05 | +24.1% | +5.3% | +0.0% | +9.5% |
| short | wm0.05 | +9.3% | +0.1% | +0.0% | +12.6% |
| equal | wm0.05 | +17.3% | +4.4% | +0.0% | +2.2% |

worst of first four: wm0.02 5.3, wm0.05 0.1, tuned 12.6, default 24.1
equal: best limit max32 beats wm0.05 by -1.5% | best fixed limit in hindsight over four: (11.1, 'max32')
