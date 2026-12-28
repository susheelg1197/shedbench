#!/bin/sh
# Eight runs side by side, 30 minutes, for each of two seeds. Usage: run.sh PROGRAM. Writes output.txt.
cd "$(dirname "$0")"
: > output.tmp
for seed in 1 2; do
  for dist in ln0.5 ln1.0; do
    for c in "min 1.0 200" "mean 1.0 200" "mean 1.5 200" "mean 1.5 1000"; do
      set -- "$1" $c
      "$1" run -feed $2 -tol $3 -cap $4 -dist $dist -seed $seed >> output.tmp &
    done
  done
  wait
done
{ echo "dist,feed,tol,cap,seed,phase,requests,rejected_pct,work_pct,mean_limit,p50_ms,p99_ms,max_client_lag_ms,errors"; sort output.tmp; } > output.txt
rm output.tmp
