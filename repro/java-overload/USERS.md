# How public projects feed Netflix's Gradient2Limit

GitHub code search on December 29, 2026: `Gradient2Limit.newBuilder` and `Gradient2Limit.newDefault` in Java, `Gradient2Limit` in Kotlin and Scala (40 files). Left out: tests, demos, examples, copies of other projects, ports, and Netflix's own repository. Ten projects build the class themselves. Read in each project's main branch that day:

| Project | File | What the algorithm receives |
|---|---|---|
| openzipkin/zipkin | ThrottledStorageComponent.java | every request |
| opensearch-project/OpenSearch | ActionConcurrencyLimiterRegistry.java | every request (Gradient2 is an option; the default is Vegas) |
| datahub-project/datahub | AdaptiveCapacityLimiter.java | every request |
| cashapp/misk | ConcurrencyLimitsModule.kt | every request (Gradient2 is an option) |
| bytedance/CloudShuffleService | ShuffleClientImpl.java | every request |
| hhru/nuts-and-bolts | ConcurrencyLimitFilter.java | every request |
| streamarr/streamarr-server | AdaptiveAdmission.java | every request |
| camunda/camunda | LimitCfg.java | window average, by default (Gradient2 is an option) |
| nlnwa/veidemann-frontier | FrontierApiServer.java | window average |
| tmjoris/sieve | Limits.java | window average |

So seven of ten give it single response times. Whether that does harm depends on the response times, the load and the settings (see the [README](README.md)); this table says nothing about that. Code search does not see private code and may miss public files.
