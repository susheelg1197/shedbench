#!/usr/bin/env bash
# bash collect_limits2.sh RUN_ID ...: fetch the rows of the second request-limit test and judge them
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results-limits2
for id in "$@"; do
  [ -d "results-limits2/raw-$id" ] || gh run download "$id" -R susheelg1197/shedbench -D "results-limits2/raw-$id"
done
cat results-limits2/raw-*/*/out.jsonl > results-limits2/limits.jsonl
python3 judge_limits2.py results-limits2/limits.jsonl | tee results-limits2/judged.txt
