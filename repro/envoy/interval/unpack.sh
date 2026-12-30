#!/bin/bash
# ./unpack.sh OUT_DIR: puts raw/ back into the folders that judge.py reads
set -e; cd "$(dirname "$0")"; O=${1:?output folder}
for f in raw/*.txt; do n=$(basename "$f" .txt); g=$(echo "$n" | sed -E 's/.*-(step|healthy)([0-9])-.*/\1\2/'); mkdir -p "$O/$n"; cp "$f" "$O/$n/results-$g.txt"; xz -dc "raw/$n.scrape.raw.xz" > "$O/$n/scrape-$g.raw"; done
