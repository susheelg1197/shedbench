#!/usr/bin/env python3
"""Builds trace.json (file order) and trace_ordered.json (time order) from ../papertrace/data/alibaba2022_rt.csv,
which ../papertrace/fetch.sh makes from the public trace. Columns: timestamp_ms, service, interface, rt_ms."""
import csv, json, sys, os
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'papertrace', 'data', 'alibaba2022_rt.csv')
rows = {}
for t, s, i, rt in csv.reader(open(src)):
    rows.setdefault(f'{s}/{i}', []).append((int(t), float(rt)))
json.dump({k: [r for _, r in v] for k, v in rows.items()}, open('trace.json', 'w'))
json.dump({k: [r for _, r in sorted(v, key=lambda x: x[0])] for k, v in rows.items()}, open('trace_ordered.json', 'w'))
