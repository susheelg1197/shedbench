#!/usr/bin/env bash
# bash collect_shipped.sh RUN_ID: fetch the rows of SHIPPED-PLAN.md and judge them
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results-shipped; W="${TMPDIR:-/tmp}/raw-$1"
[ -d "$W" ] || gh run download "$1" -R susheelg1197/shedbench -D "$W"
cat "$W"/*/out.jsonl > results-shipped/shipped.jsonl
cp "$(ls "$W"/*/freeze.txt | head -1)" results-shipped/packages.txt
python3 judge_shipped.py results-shipped/shipped.jsonl | tee results-shipped/judged.txt
