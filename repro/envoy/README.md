# Envoy's adaptive concurrency probe: code, settings, predictions and results

Everything behind the paper "Two Ways a Latency Probe Rejects Healthy Traffic: Envoy's Adaptive Concurrency Filter, Calculated and Measured" (manuscript, December 2026): unmodified Envoy 1.40.2 in front of a test server, with response times from the public Alibaba 2022 microservice trace.

## Rebuild the input
1. `../papertrace/fetch.sh` streams the first 30 minutes of the public trace and keeps the 19 interfaces (rules in `../papertrace/select.py`). The raw trace is not stored here.
2. `python3 make_trace.py` writes `trace.json` and `trace_ordered.json` (checked to be identical to the files used).

## Run a test
- `CGO_ENABLED=0 GOOS=linux go build -o harness main.go` (set GOARCH to the machine's).
- `cp configs/arms-<group>.json configs/envoy-<group>.json .` then `./run.sh <group>`. It needs Docker and pulls `envoyproxy/envoy:v1.40.2`. A run takes 15-20 minutes; run one group at a time.
- `main.go` is the test server, load generator and stats scraper in one binary. Earlier versions are kept as `main-64.go.txt` and `main-presteps.go.txt`.
- `gen_*.py` wrote the configs of each group; `configs/` holds the files actually used.

## Results
- `results/results-<group>.txt`: one line per setting and load phase. Requests refused (503), timeouts, useful work as a share of capacity, latency, and the load generator's worst lag. Runs with a lag above 0.3 s were void where a prediction file says so.
- `scrape/scrape-<group>.raw.xz`: Envoy's filter stats every 0.2 s (seconds, setting, blocked so far, probe active, limit, baseline ms).
- `first-run/`: the first run over all 19 interfaces with the documentation example.
- `build.py` rebuilds all eight tables of the paper from `results/` (checked byte for byte). `text_numbers.py` recomputes the main numbers that stand only in the paper's text and compares them with it (all agree, December 29). The two figures were drawn from `results/sweep_check.txt` and the probe groups.

- `second-machine/`: the order test on two other machines, x86 and ARM Linux: all six predictions held ([results](second-machine/RESULTS.md)); the documentation's example with only `request_count` raised to 500 refused 0.1% on average instead of 4.6 and 5.0% ([results](second-machine/docs-example/RESULTS.md)); the cloud guide's settings for 500 workers gave the same losses ([results](second-machine/cloud/RESULTS.md)); the paper's other single runs were repeated too, and one figure moved from 0.4 to 3% ([results](second-machine/single/RESULTS.md)). `ewma-real/`: Envoy's new probe-free controller in a real Envoy. After a slowdown it refused 85 to 88% for five minutes, and after two hours of overload admitted requests took 1.26 s instead of 0.08 s; eight of nine predictions held ([results](ewma-real/RESULTS.md)). `second-trace/`: the filter with response times from Microsoft's public function trace; the paper's settings lose at most 0.4% on six of eight functions and 1 to 2.5% on two ([results](second-trace/RESULTS.md)). `untested-twelve/`: Envoy's defaults on the twelve services the paper did not try; two of them lose 8 to 16% instead of 2.2%. They were picked out beforehand from their response times, but the reason behind that choice turned out to be wrong ([results](untested-twelve/RESULTS.md)).

- `default-cap/`: all runs above raised Envoy's own request limits from 1,024 to 10,000. With the default limits, Envoy without the filter does 98 to 100% of the possible work at 150% load and has almost no timeouts ([results](default-cap/RESULTS.md)).

- `interval/`: how often Envoy should measure, 60 or 300 seconds, in normal traffic and after a slowdown ([results](interval/RESULTS.md)). With the defaults, 300 s and even response times, a server that became 1.8 times slower had 83% of requests refused for about four minutes; one that became 2.5 times slower recovered in seconds.

- `gateway/`: the filter behind a gateway with several routes ([results](gateway/README.md)): with one limit for all routes, a slow route made a healthy one lose 20 to 22% of its requests; with one limit per route 1 to 5%.

## Predictions
`results/*_prediction.txt` were written before the runs they predict. Results were appended to the same files afterwards, below the predictions, with the time they were read, so the file dates do not prove the order; the text does not either. Treat them as a lab notebook.

## Models
`./models.sh` runs all eleven scripts and compares them with the saved output (needs `trace.json`, about half a minute; 11 of 11 the same on December 28). One by one: `probe_cost.py` (traffic lost to a small probe), `formula.py` and `sweep_check.py` (biased baseline), `ali_drain.py` (probe length with calls already running), `notail.py` (interfaces B and C without the calls of 30 s), `window_sim.py`, `per_window.py`, `collapse.py`.

## Known limits
The paper's own runs used one machine and one Envoy version (1.40.2). The repeats in `second-machine/`, `second-trace/` and `untested-twelve/` used two others, x86 and ARM; `ewma-real/` used Envoy 1.41.0-dev. The paper's runs have generated (Poisson) arrivals and response times rescaled to a mean of 80 ms; where a later test differs, its own page says so. Interfaces B and C (MS_15600) contain calls of 30.0-30.1 s that look like timeouts.
