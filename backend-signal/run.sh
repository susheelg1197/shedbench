#!/bin/sh
# Re-runs the simulations into results/rerun and compares them with the saved output.
# ./run.sh = every set but the 2-hour one (a few minutes); ./run.sh all = that too.
set -e
cd "$(dirname "$0")"
mkdir -p results/rerun
(cd sim && go build -o ../results/rerun/sim .)
sets="main:round2 faults:round1 cost:round2 sens:round1 limit:round3"
[ "$1" = all ] && sets="$sets long:round2"
for s in $sets; do
  n=${s%%:*}; r=${s##*:}
  results/rerun/sim -set "$n" > "results/rerun/$n.txt"
  if cmp -s "results/rerun/$n.txt" "results/${r}_$n.txt"; then echo "$n: same as saved"; else echo "$n: DIFFERS from results/${r}_$n.txt"; fi
done
