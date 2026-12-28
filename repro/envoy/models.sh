#!/bin/bash
# Runs every model script in ./models-work and compares its output with results/. Needs python3 and trace.json
# (../papertrace/fetch.sh, then python3 make_trace.py). A few minutes. The tables need only: python3 build.py
set -u
cd "$(dirname "$0")"
[ -f trace.json ] || { echo "trace.json is missing: run ../papertrace/fetch.sh, then python3 make_trace.py"; exit 1; }
W=$PWD/models-work; rm -rf "$W"; mkdir "$W"
cp -- *.py trace.json trace_ordered.json configs/*.json results/*_prediction.txt "$W"/
python3 - "$W" <<'P'
import glob, lzma, os, sys
for f in glob.glob("scrape/*.raw.xz"):
    open(os.path.join(sys.argv[1], os.path.basename(f)[:-3]), "wb").write(lzma.open(f).read())
P
cd "$W"; bad=0
one() { python3 "$1.py" > "$1.txt" 2> "$1.err"; if cmp -s "$1.txt" "../results/$1.txt"; then echo "$1: same as saved"; else echo "$1: DIFFERS from results/$1.txt $(tail -n 1 "$1.err")"; bad=1; fi; }
one formula; one window_sim; one per_window          # each reads the output of the one before
for s in probe_cost sweep_check ali_drain ali_fix ali_model notail collapse probe_split; do one $s; done
exit $bad
