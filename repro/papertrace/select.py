#!/usr/bin/env python3
"""Applies the selection rule to per-file histograms (service,interface,rt_ms,count) and writes interfaces.txt.

Rule, over the first 30 minutes (ten 3-minute files) of the Alibaba 2022 MSCallGraph table, RPC calls only:
  1. at least 5000 calls;
  2. calls present in all ten files, and no file holding more than 30% of them (drops bursts);
  3. 0.1st-percentile response time of at least 10 ms (the window minimum lives near this percentile,
     so the trace's 1 ms resolution is at most a tenth of it).
Usage: select.py agg_0.csv ... agg_9.csv > interfaces.txt   (counts per filter go to stderr)
"""
import sys, collections
hist = collections.defaultdict(collections.Counter)
perfile = collections.defaultdict(lambda: [0] * (len(sys.argv) - 1))
for i, path in enumerate(sys.argv[1:]):
    for line in open(path):
        p = line.rstrip().split(",")
        if len(p) != 4:
            continue
        try:
            rt, c = float(p[2]), int(p[3])
        except ValueError:
            continue
        if rt < 0:
            continue
        k = p[0] + "," + p[1]
        hist[k][rt] += c
        perfile[k][i] += c
print("interfaces with RPC calls:", len(hist), file=sys.stderr)
s1 = [k for k in hist if sum(hist[k].values()) >= 5000]
print("after rule 1 (>=5000 calls):", len(s1), file=sys.stderr)
s2 = [k for k in s1 if min(perfile[k]) > 0 and max(perfile[k]) <= 0.3 * sum(perfile[k])]
print("after rule 2 (all files, no file >30%):", len(s2), file=sys.stderr)
def q(h, p):
    n = sum(h.values()); t = p * n; a = 0
    for v in sorted(h):
        a += h[v]
        if a > t:
            return v
s3 = [k for k in s2 if q(hist[k], 0.001) >= 10]
print("after rule 3 (p0.1 >= 10 ms):", len(s3), file=sys.stderr)
for k in sorted(s3):
    print(k)
