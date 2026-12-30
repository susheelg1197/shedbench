# One limit per route: before and after, in a real cluster (written Dec 29, 23:33, before any run)
kind on GitHub. One Gateway policy, adaptiveConcurrency: {}. OLD = 6a3449f0b/11d4c910a (one filter per policy), NEW = one per route and listener.
| Step | OLD | NEW |
|---|---|---|
| Filters in the config dump | 1 | 3 (fast, slow, stream; none for the redirect route) |
| fast alone: 100 ms, 100 requests/s, 30 s | 2 to 10% refused | 2 to 10% |
| fast again, beside slow (2 s answers, 20 requests/s) | over 30% refused | under 12%, close to fast alone |
| stream route: 3 requests held open for 60 s, then 10 requests/s of 10 ms for 20 s | not judged (shared state) | at least 95% refused |
| fast while the 3 are held | not judged | under 12% |
