# How do public configurations set Envoy's adaptive concurrency filter?
Written December 29, 2026, 13:59, before the count.

Question: of the configuration files on GitHub that switch on the gradient controller, how many leave the probe at 3 requests (the default, first failure in the paper) and how many let at least half as many requests run as samples are collected (second failure)?

Rule: GitHub code search for min_rtt_calc_params together with gradient_controller_config in YAML and JSON. Leave out Envoy's own repository and copies of it (forks, mirrors, vendored docs and tests), schema files and generated code. One entry per repository and distinct setting. Read min_concurrency (default 3), request_count (default 50), min_concurrency_limit, percentile.

- P1 (70%): more than half leave min_concurrency unset or at 3.
- P2 (75%): fewer than a quarter collect more than 100 samples.
- P3 (60%): at least one uses the 50 / 50 of the documentation example.

## Result (December 29, 2026)
16 entries from 16 owners. 14 leave the probe at 3 requests, one uses 5, one 30.

| Repository | Kind | min_concurrency | request_count |
|---|---|---|---|
| DataDog/integrations-core | test fixture | unset (3) | 50 |
| ServiceLayerNetworking/slate-benchmark | benchmark | unset (3) | 50 |
| Wayne725/siteguard | deployment files | 3 | 50 |
| chr1st1ank/blog-assets | blog example | 3 | 10 |
| jun06t/envoy-sample | sample | 30 | 25 |
| lauralifts/loadmgt-workshop | workshop | unset (3) | 50 |
| code4it-dev/tech-cheetsheets | cheat sheet | unset (3) | 50 |
| OneUptime/blog | guide | unset (3) | 50 |
| MohammadBafkar/Roadmaps (same text in whetstone) | guide | 3 | 50 |
| anmho/website | guide | unset (3) | 50 |
| hieptran1812/my-website | guide | unset (3) | 50 |
| hung-phan/system-skills | guide | unset (3) | 50 |
| pavanvishwanatham/markdown | guide | 3 | 50 |
| shreejitverma/The-Distinguished-Engineer | guide | unset (3) | 50 |
| turbo998/ai-infra-lab | guide | unset (3) | 32 |
| yongjinhuang/yongjinhuang.github.io | guide | 5 | 50 |

- P1 held: 14 of 16. P2 held: none collects more than 50 samples.
- P3 failed: none uses the 50 / 50 of Envoy's current documentation example. Only one (30 / 25) lets that many requests run for the samples it collects. So in public files the first failure of the paper is the common case, and the second is rare outside vendor and project documentation.

Left out: Envoy's own example and copies of its documentation, a re-implementation of Envoy and its tests, programs that only parse these settings, and API code.

What this does not show: almost all entries are guides, samples or tests, not running services. GitHub's search does not index every file, and private configurations cannot be seen. An entry in this list is not a report of harm.
