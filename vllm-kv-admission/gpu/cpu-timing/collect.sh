#!/usr/bin/env bash
# bash collect.sh RUN_ID [RUN_ID ...]: fetch the rows of finished workflow runs into results/, check them, judge them.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results
for id in "$@"; do
  [ -d "results/raw-$id" ] || gh run download "$id" -R susheelg1197/shedbench -D "results/raw-$id"
done
cat results/raw-*/*/out.jsonl > results/bursts.jsonl
sort -u results/raw-*/*/freeze.txt > results/packages.txt
python3 - <<'P'
import json, collections
R = [json.loads(l) for l in open("results/bursts.jsonl")]
print(len(R), "rows;", collections.Counter((r["machine"]["name"], r["vllm"], r["torch"]) for r in R))
P
python3 judge.py "--reps=$(python3 -c "import json;print(','.join(sorted({str(json.loads(l)['rep']) for l in open('results/bursts.jsonl')})))")" results/bursts.jsonl | tee results/judged.txt
