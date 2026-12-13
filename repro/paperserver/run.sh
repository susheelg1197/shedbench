#!/bin/sh
# 24 runs side by side, 40 minutes each (first 10 discarded). Writes output.txt.
cd "$(dirname "$0")"
: > output.tmp
for cfg in "ln0.25 1.0" "ln0.5 1.0" "ln1.0 1.0" "ln1.0 1.5"; do
  set -- $cfg
  for feed in min mean; do
    for seed in 1 2 3; do
      ./paperserver run -feed $feed -dist $1 -tol $2 -seed $seed -dur 40m -warm 10m >> output.tmp &
    done
  done
done
wait
{ echo "dist,feed,tol,load,seed,requests,rejected_pct,mean_limit,p50_ms,p99_ms,drawn_ms,slept_ms,max_client_lag_ms,errors"; sort output.tmp; } > output.txt
rm output.tmp
