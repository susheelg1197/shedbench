# Related work and where this study sits

Status: working notes from seven web searches (Dec 12, 2026). Not yet a full
literature review. Every entry needs to be read in full and cited from the
official proceedings before a paper goes out.

## Research systems (each evaluated by its own authors, on its own setup)

| Work | Venue | Idea | Evaluated against |
|---|---|---|---|
| DAGOR | SoCC 2018 | Priority-based admission across WeChat's services | CoDel, SEDA, random shedding |
| Breakwater | OSDI 2020 | Credit-based admission for microsecond RPCs | Its own baselines |
| TopFull | SIGCOMM 2024 | Per-API rate control at the entry point, learned controller | DAGOR, Breakwater |
| Rajomon | NSDI 2025 | Token-and-price market between clients and services | DAGOR, Breakwater, TopFull |
| BLOC | ACM TAAS 2024 | Load balancing plus admission control in sidecars | (to read) |

## Metastable failures (why the retry scenario matters)

- Bronson et al., "Metastable Failures in Distributed Systems", HotOS 2021.
- Huang et al., "Metastable Failures in the Wild", OSDI 2022: 21 metastable
  outages found in about 600 public postmortems; load shedding is a common way out.
- Isaacs et al., "Analyzing Metastable Failures", HotOS 2025.
- Two 2025-2026 arXiv papers on formal analysis and reproduction of retry
  storms (2510.03551, 2606.00942). Peer-review status not checked.

## Industry material (design descriptions and field reports, no controlled comparison)

- Netflix, "Performance Under Load" (2018) and the concurrency-limits library.
- Envoy adaptive concurrency filter documentation (still marked experimental).
- GitLab Gitaly adaptive concurrency limit design document.
- Assorted single-system blog posts.

## The gap this study targets

1. The research systems above are not what most teams deploy. Teams install
   small in-process libraries: go-concurrency-limits (Netflix port),
   failsafe-go, CoDel locks, or a plain rate limit.
2. No source found so far compares those libraries with each other under
   one harness, with repeated runs and published code.
3. No source found so far reports how those libraries behave at their
   shipped defaults, which is how most adopters run them.

Claim to defend: "an independent, repeatable comparison of the overload
protection libraries Go services actually use, at their defaults". It is a
measurement contribution, not a new algorithm.

## Still to do before any submission

- Read the five research papers in full; check whether any artifact already
  includes library baselines.
- Search ICPE, SoCC, Middleware, and EuroSys proceedings 2019-2026 for
  "adaptive concurrency" and "load shedding" evaluations.
- Check Envoy and Netflix issue trackers for existing benchmark threads.
- Decide whether to add Breakwater's open-source code as a research baseline.

## Sources

- https://arxiv.org/pdf/1806.04075 (DAGOR)
- https://www.usenix.org/conference/osdi20/presentation/cho (Breakwater)
- https://ina.kaist.ac.kr/projects/topfull (TopFull)
- https://www.usenix.org/conference/nsdi25/presentation/xing (Rajomon)
- https://www.usenix.org/publications/loginonline/metastable-failures-wild
- https://cdn.amazon.science/a4/ff/894a054e485f9d80936e796fbd07/analyzing-metastable-failures.pdf
- https://netflixtechblog.medium.com/performance-under-load-3e6fa9a60581
- https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/adaptive_concurrency_filter
- https://handbook.gitlab.com/handbook/engineering/architecture/design-documents/gitaly_adaptive_concurrency_limit
