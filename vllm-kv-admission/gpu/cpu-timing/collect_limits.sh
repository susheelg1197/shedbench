#!/usr/bin/env bash
# bash collect_limits.sh RUN_ID ...: fetch the rows of the request-limit test and judge them
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results-limits
for id in "$@"; do
  [ -d "results-limits/raw-$id" ] || gh run download "$id" -R susheelg1197/shedbench -D "results-limits/raw-$id"
done
cat results-limits/raw-*/*/out.jsonl > results-limits/limits.jsonl
python3 judge_limits.py results-limits/limits.jsonl | tee results-limits/judged.txt
