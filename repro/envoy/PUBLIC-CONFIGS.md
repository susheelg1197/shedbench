# How do public configurations set Envoy's adaptive concurrency filter?
Written December 29, 2026, 13:59, before the count.

Question: of the configuration files on GitHub that switch on the gradient controller, how many leave the probe at 3 requests (the default, first failure in the paper) and how many let at least half as many requests run as samples are collected (second failure)?

Rule: GitHub code search for min_rtt_calc_params together with gradient_controller_config in YAML and JSON. Leave out Envoy's own repository and copies of it (forks, mirrors, vendored docs and tests), schema files and generated code. One entry per repository and distinct setting. Read min_concurrency (default 3), request_count (default 50), min_concurrency_limit, percentile.

- P1 (70%): more than half leave min_concurrency unset or at 3.
- P2 (75%): fewer than a quarter collect more than 100 samples.
- P3 (60%): at least one uses the 50 / 50 of the documentation example.
