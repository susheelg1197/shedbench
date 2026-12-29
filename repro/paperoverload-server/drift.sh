#!/bin/sh
# The runs of DRIFT-PREDICTIONS.md: eight side by side, 30 minutes, for each of two seeds. Usage: drift.sh PROGRAM. Writes drift.txt.
cd "$(dirname "$0")"
: > drift.tmp
for seed in 1 2; do
  while read dist tol cap q long; do
    "$1" run -feed mean -minutes -dist $dist -tol $tol -cap $cap -q $q -long $long -seed $seed >> drift.tmp &
  done <<RUNS
ln0.25 1.0 200 4 600
ln0.5 1.0 200 8 600
ln0.5 1.0 200 4 300
ln0.5 1.0 200 4 150
ln1.0 1.0 200 8 600
ln1.0 1.0 200 4 150
ln0.5 1.2 1000 4 600
ln0.25 1.5 1000 4 600
RUNS
  wait
done
{ echo "dist,feed,tol,cap,allowance,long,seed,max_client_lag_ms,errors,limit in each minute of the run"; sort drift.tmp; } > drift.txt
rm drift.tmp
