# The trace test without calls that look like timeouts

Two of the 19 trace interfaces, both of service MS_15600, contain 111 calls between 30.0 and 30.1 s. They look like timeouts, though the trace does not say so. This repeats the closed loop of [../papertrace](../papertrace) without them, at 70% load, tolerance 1, independent draws:

| Interface | Limiter fed the | All calls | Without the 111 calls |
|---|---|---|---|
| R (KLH0K5XWXZ) | window minimum | 7.2% rejected | 7.0% |
| R | window mean | 56.1% | 0.0% |
| S (KraG_YzyRm) | window minimum | 56.9% | 56.9% |
| S | window mean | 32.4% | 0.0% |

So the rejections of the mean-fed limiter come from these calls, and those of the minimum-fed one do not. At 90% load the mean-fed limiter rejects 0.4% and 0.2% without them. Replayed in trace order it rejects nothing at either load.

This does not make the calls irrelevant: a service whose callers wait for a 30 s timeout does see such times, and there the mean is a poor signal at tolerance 1. At tolerance 1.5 it rejected nothing even with them.

[Predictions](PREDICTIONS.md), written before the runs: N1, N2, N3 and N5 held. N4 missed: in trace order the mean-fed limiter rejects nothing. Full output: [output.txt](output.txt). Run `go run ./repro/papertrace-notimeout` after `repro/papertrace/fetch.sh`.
