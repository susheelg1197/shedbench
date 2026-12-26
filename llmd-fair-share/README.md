# Estimates at dispatch in llm-d's weighted-fair-share: three attempts

Scenarios for the `chargeEstimateAtDispatch` option proposed in llm-d/llm-d-router#5862. They drive the real `Pick` and `ResponseBody` code with mock queues and a simulated clock. No cluster was involved.

- `scenario-table.md`: all results. d07f6a2a is the pull request; the other three are attempts to stop it from losing refunds.
- `*.patch`: each attempt, against d07f6a2a.
- `run_suite.py`: `python3 run_suite.py REPO OUT old=d07f6a2a` runs a version from a clone of llm-d-router that has that commit. To run an attempt, apply its patch and pass the path of the patched file, as in `new=/path/to/weightedfairshare.go`.

What came out: the first two attempts restore the share of a flow with uneven output lengths but let one flow starve others in some arrival patterns. The third avoids that in all but one limit, at the price of much more state and a slower `Pick`, and is worse than d07f6a2a when two flows start cold together.
