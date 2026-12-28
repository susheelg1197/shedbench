"""Applies the paper's selection rule to a second company's data: the Azure Functions Invocation Trace 2021.
usage: select_azure.py TRACE.txt   ->  trace_azure.json (ms, in order of start), selection.txt

The rule is the one of ../../papertrace/select.py, carried over before any of this data was looked at:
  1. at least 5,000 calls;
  2. calls in all ten equal slices of the trace's time, and no slice with more than 30% of them;
  3. 0.1st-percentile duration of at least 10 ms.
If more than eight functions pass, the first eight by name are taken. The names are encrypted, so that order says nothing about them."""
import collections, csv, json, sys
rows = collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1])):
    end, d = float(r["end_timestamp"]), float(r["duration"])
    if d >= 0: rows[r["app"][:12] + "/" + r["func"][:12]].append((end - d, end, d * 1000))
lo = min(x[1] for v in rows.values() for x in v); hi = max(x[1] for v in rows.values() for x in v)
def share(v):
    c = [0] * 10
    for _, e, _ in v: c[min(9, int(10 * (e - lo) / (hi - lo)))] += 1
    return min(c), max(c) / len(v)
q = lambda v, p: sorted(x[2] for x in v)[int(p * len(v))]
s1 = {k: v for k, v in rows.items() if len(v) >= 5000}
s2 = {k: v for k, v in s1.items() if share(v)[0] > 0 and share(v)[1] <= .3}
s3 = {k: v for k, v in s2.items() if q(v, .001) >= 10}
with open("all_passing.csv", "w") as f:  # every function that passes, in papertrace's format: timestamp_ms,service,interface,rt_ms
    for k in sorted(s3):
        for x in sorted(s3[k]): print(f"{x[0]*1000:.3f},{k.replace('/', ',')},{x[2]:.3f}", file=f)
take = sorted(s3)[:8]
with open("selection.txt", "w") as f:
    print("calls", sum(map(len, rows.values())), "functions", len(rows), "| after rule 1:", len(s1), "| after rule 2:", len(s2), "| after rule 3:", len(s3), "| taken:", len(take), file=f)
    for k in take:
        v = s3[k]; print(k, "calls", len(v), "mean ms %.1f" % (sum(x[2] for x in v) / len(v)), "p10 %.0f p50 %.0f p90 %.0f p99 %.0f max %.0f" % (q(v, .1), q(v, .5), q(v, .9), q(v, .99), max(x[2] for x in v)), file=f)
json.dump({k: [round(x[2], 3) for x in sorted(s3[k])] for k in take}, open("trace_azure.json", "w"))
print(open("selection.txt").read())
