# Half-open recovery in vLLM Router: cost of one probe at a time

Scripts and raw data for the tables in
[vllm-project/router#764](https://github.com/vllm-project/router/pull/764). The pull request makes a half-open
circuit breaker admit one request at a time. These runs show what that costs and saves against `main`.

**Result in one line.** With 60 s streams at 85% load, a healthy worker takes about 3 minutes to return to full
use instead of a few seconds, and 170-277 of about 550 requests are late instead of 6-31. If the worker comes
back broken for four minutes, 3-4 requests fail instead of 151-163.

## Check the tables

    cd router-764
    python3 defaults_summary.py | diff - defaults.txt    # no output: the raw files give the same numbers

## Run it again

Build the router at the three commits and put the binaries in one folder as `main_1240305`, `f3f4513` and
`head_1d5b186`. Then `./defaults.sh <folder>` (about 45 minutes, Python 3.13, no packages).

## Files

| File | What it is |
|---|---|
| `run_one.py` | One run: four mock workers, one real router binary, one open-loop client |
| `defaults.sh` | The 45 runs behind the tables, 3 seeds each |
| `defaults/*.json` | Raw result of each run: every request, circuit transitions, router log lines |
| `defaults_summary.py`, `defaults.txt` | Summary per run |
| `disturbance.py`, `disturbance.txt` | Delay added by the test machine |
| `defaults-disturbed.txt` | Summary of an earlier batch that was thrown out |

File names are `<case>-<build>-<seed>.json`. `bound_*` are the sticky-session cases. In `defaults.txt`, `back`
is seconds until the circuit closed, `late` and `failed` count requests in the 600 s after the first half-open,
and `s503` counts 503s sent to clients.

## Limits

- The workers are mocks with a fixed token rate and 16 slots. This shows router timing, not engine behavior.
- Clients that fail do not try again. That flatters `main` when the worker comes back broken.
- One laptop, up to 30 runs at once, and it was swapping. The test's event loop was late by up to 794 ms. The
  results use limits of 10 s and 60 s.
- An earlier batch ran while other programs were compiling, so its rows were run again with at most 30 at once.
  Its summary is included. A first batch used a 3600 s health-check interval instead of the default and is not
  included.
- The builds are from before the pull request's later merge of `main`.
- `run_one.py` has options from a wider study that these runs do not use, such as `--rule`.
- Changed in the raw files: only the folder path in `cmd`.
