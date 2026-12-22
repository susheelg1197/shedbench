# Reply to carrollco on Envoy PR 47989. POSTED Dec 17, 2026 with Susheel's yes: https://github.com/envoyproxy/envoy/pull/47989#issuecomment-7811067174
In reply to: https://github.com/envoyproxy/envoy/pull/47989 comment of Dec 17, 13:46 UTC. Figures: results_slow.txt (constant times column), results_pool.txt. Pooling sentences added Dec 17, 10:30 AM, after the first version was shown to Susheel.

---
@carrollco Yes please, running it against the Envoy code would settle it. The simplest case needs no trace: the defaults, every response exactly 500 ms, and steady demand for more than 3 requests at once. Three in flight then complete about 6 per second, never 10, so the limit should stay at 3. In my port (64 workers, 70% load, 30 minutes) it stayed at 3 at a constant 350 ms and above, and rose normally at 300 ms.

That could also be the merge test for this case: with a constant 500 ms response time and spare capacity, the limit should leave its starting value within a stated time. I agree that pooling samples across windows is the better fix. I tried it in my port, letting the limit update from the same pooled batch the baseline uses, and none of the 57 runs at a 1 s mean got stuck; they refused at most 0.3% over the last 10 minutes. It does not address the growth under sustained overload that you reported.
