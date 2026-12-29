"""Where the refusals of Envoy's defaults fall on T01 and T10: while Envoy measures, in the 0.2 s next to a measurement, or between measurements;
and, for those between, how many came while the baseline with its 25% buffer was below the true median.
usage: python3 refusal_split.py TRACE_ORDERED.json     (reads scrape-tw1 and scrape-tw4 beside this file; log lines: second, arm, refused so far, measuring, limit, baseline ms)"""
import collections, glob, json, lzma, os, sys
H = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(sys.argv[1]))
ids = {"T01": "FME9Tstnuy", "T10": "VqY4vkqzu-"}; med = {}
for k, v in T.items():
    for a, i in ids.items():
        if k.endswith("/" + i): med[a] = sorted(v)[len(v) // 2] * 80 / (sum(v) / len(v))
for f in sorted(glob.glob(H + "/scrape/*.xz")):
    rows = collections.defaultdict(list)
    for l in lzma.open(f, "rt"):
        p = l.split()
        if len(p) == 6 and p[1][:3] in ids and p[1].endswith("_gw") and float(p[0]) > 30: rows[p[1][:3]].append([float(p[0])] + [float(x) for x in p[2:]])
    for a, r in sorted(rows.items()):
        c = collections.Counter()
        for x, y in zip(r, r[1:]):
            k = ("between", "edge", "measuring")[int(x[2] + y[2])]; n = y[1] - x[1]; c[k] += n
            if k == "between" and 1.25 * x[4] < med[a]: c["low"] += n
        s = c["between"] + c["edge"] + c["measuring"]
        print(f"{os.path.basename(f)[:-7]:28s} {a}  refused {s:6.0f}   measuring {100*c['measuring']/s:4.1f}%  edge {100*c['edge']/s:4.1f}%  between {100*c['between']/s:4.1f}%   of these with a low baseline {100*c['low']/max(1,c['between']):5.1f}%   low baseline, share of all {100*c['low']/s:4.1f}%")
