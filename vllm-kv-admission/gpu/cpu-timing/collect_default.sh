#!/usr/bin/env bash
# bash collect_default.sh RUN_ID ...: fetch the rows of the 2% test and judge them
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results-default
for id in "$@"; do
  [ -d "results-default/raw-$id" ] || gh run download "$id" -R susheelg1197/shedbench -D "results-default/raw-$id"
done
cat results-default/raw-*/*/out.jsonl > results-default/default.jsonl
python3 judge_default.py results-default/default.jsonl | tee results-default/judged.txt
