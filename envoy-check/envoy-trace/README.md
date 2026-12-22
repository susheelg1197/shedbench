# Real Envoy 1.40.2, documentation example settings, public-trace response times (Dec 16, 2026)
All 19 interfaces from Paper 1's public Alibaba 2022 trace sample, chosen before this test. 64 workers, 70% load (about 45 busy), Poisson arrivals, 930 s each with the first 30 s dropped, about 500,000 requests per interface.
Reading fixed before the run: count interfaces above 1% refused.

**Result: 8 of 19 above 1%** (10.5, 4.8, 3.4, 3.2, 3.1, 2.5, 1.9, 1.3%). Next: 0.67%. The other ten: 0.06% or less. Steady control: 0.02%.
Refusals come in bursts: worst 30 s was 12-39% for those eight.
The service really was healthy: 0.2-0.65% of admitted requests waited for a worker, in the control too.

Limits: response times rescaled to an 80 ms mean, drawn independently (no bursts or slow periods), +-0.5 ms added because the trace is rounded; one run each; worker wait counted only for admitted requests; worst generator lag 155 ms; one machine.
Raw: results.txt, minrtt-*.raw, trial-60s.txt (60 s trial, not used).
