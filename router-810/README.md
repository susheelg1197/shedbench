# Occupancy estimate for a router that polls its workers

Simulation and exhaustive small-case checks for section 4 of [vllm-project/router#810](https://github.com/vllm-project/router/issues/810).

Run `python3 check_exact.py` (seconds) and `python3 run.py` (about 8 minutes on 8 cores; `--quick` about 1 minute). Python 3.9 or newer, no packages.

`PREDICTIONS.md` was written before the runs; two of its six predictions failed. `RESULTS.md` has the findings and limits, `results.txt` the full output. Written with an AI assistant.
