#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f 'run2.sh repeats' >/dev/null; do sleep 3; done
./run2.sh baseline 330
echo "== repeats (60 s interval)"; cat results-repeats.txt; python3 minrtt.py repeats
echo "== baseline (5 s interval)"; cat results-baseline.txt; python3 minrtt.py baseline
