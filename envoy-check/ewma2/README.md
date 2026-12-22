# Simulation for envoyproxy/envoy#47989 (probe-free EWMA adaptive concurrency controller)

`main.go` is a Go port of `ewma_controller.cc` at `8779f4b`, with exact medians instead of circllhist. It also includes the proposed "limit moves are the probe" change: run it with `fix` on, plus the stricter `third` variant.

The simulator:
- An event simulation of one proxy in front of a backend with 64 workers and a FIFO queue.
- Poisson arrivals. Optional external load bypasses the proxy.
- The backend drops requests that waited more than 1 s, the timeout.

Run with `go run . <set>`, where set is `step`, `over`, `steady`, `all`, `adv`, `rev`, `sens` (with `TH=cut,raise,rttCut,rttRaise`) or `shared`.

Inputs and outputs:
- `trace.json`: service-time samples from the public Alibaba microservice trace. `main.go` expects it at `../envoy-remedy/trace.json`.
- `PREDICTIONS.md`: predictions written before each run, with results and failed predictions.
- `results_*.txt`: raw output.
