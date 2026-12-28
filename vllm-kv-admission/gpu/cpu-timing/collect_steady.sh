#!/usr/bin/env bash
# bash collect_steady.sh RUN_ID ...: fetch the steady rows and write RESULTS-STEADY.md
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results-steady
for id in "$@"; do
  [ -d "results-steady/raw-$id" ] || gh run download "$id" -R susheelg1197/shedbench -D "results-steady/raw-$id"
done
cat results-steady/raw-*/*/out.jsonl > results-steady/steady.jsonl
python3 make_steady_results.py results-steady/steady.jsonl steady_predicted.json RESULTS-STEADY.md
