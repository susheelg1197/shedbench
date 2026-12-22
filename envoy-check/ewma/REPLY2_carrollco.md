# Second reply to carrollco on Envoy PR 47989 POSTED Dec 17, 18:39 ET with Susheel's yes: https://github.com/envoyproxy/envoy/pull/47989#issuecomment-7824764144
In reply to: https://github.com/envoyproxy/envoy/pull/47989#issuecomment-7822906090 (Dec 17, 22:15 UTC).
Context: commit 16e0effbb by the PR author pools samples and its message uses our 500 ms case.

---
@carrollco Thank you for running it on the controller's own code. That confirms the stall at the old head, and that 16e0effbb fixes it from 350 ms up to 1 s.

The 10 s edge follows from the batch lifetime: at a limit of 3, each round trip adds 3 samples, so reaching 10 takes 4 round trips, and they fit inside the 30 s lifetime only when the RTT is under 10 s. Keeping the partial batch while the limit is at its minimum, as you suggest, would remove the edge.

@anton-oai, adding `10000ms` to the latency list in `SlowHealthyBackendLeavesDefaultLimit` should show it at the current head (I have not built Envoy to run it). The test's 30-minute loop and its 15-30 s expectation would need to scale with the RTT.

Changed 6:30 PM: the author already added a 500 ms and 1 s test (SlowHealthyBackendLeavesDefaultLimit), so the offer to write one was dropped.
