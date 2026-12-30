#!/usr/bin/env bash
# bash collect_block.sh RUN_ID: fetch the block-size rows and judge them (BLOCK-PLAN.md)
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p results-block
[ -d "${TMPDIR:-/tmp}/raw-$1" ] || gh run download "$1" -R susheelg1197/shedbench -D "${TMPDIR:-/tmp}/raw-$1"
cat "${TMPDIR:-/tmp}/raw-$1"/*/out.jsonl > results-block/block.jsonl
cp "$(ls "${TMPDIR:-/tmp}/raw-$1"/*/freeze.txt | head -1)" results-block/packages.txt
python3 judge_block.py results-block/block.jsonl | tee results-block/judged.txt
