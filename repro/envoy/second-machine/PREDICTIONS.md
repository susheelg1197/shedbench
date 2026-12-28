# The same test on two other machines: predictions
Written December 28, 2026, 17:31 (US Eastern), before any run on these machines.

**What runs.** Groups order0 to order4, unchanged: the eight services of the paper's order test (`configs/arms-order*.json`), each with the documentation example, the settings the paper recommends (rc500f51m51) and the filter off, 70% load, 15.5 minutes, Envoy 1.40.2. Machines: GitHub's free 4-core Linux runners, x86 (ubuntu-24.04) and ARM (ubuntu-24.04-arm). One run each. All earlier runs were on one Mac.

**Void rule.** A group whose load generator was ever more than 300 ms late is void and is run once more. Both runs are kept.

| | Prediction, on each machine | Confidence |
|---|---|---|
| E1 | Filter off: 0.00% refused for every service | 97% |
| E2 | Recommended settings: at most 0.5% refused for every service | 88% |
| E3 | Documentation example: service A (snP) is refused most | 78% |
| E4 | Service A loses at least 7.5% | 72% |
| E5 | Mean loss over the eight services with the documentation example is between 2.7 and 5.5% (4.1% on the Mac) | 75% |
| E6 | No group is void | 60% |

If E1 to E3 fail, the paper's main result depends on the machine, and the paper must say so.
