"""The numbers in the paper's text that stand in no table, from the saved results. usage: python3 text_numbers.py     Prints claim, value from the results, and whether they agree."""
import collections, glob, lzma, re
L = re.compile(r"^(\S+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+)")
def rows(p): return [(m[1], float(m[2]), float(m[3]), float(m[4]), float(m[5]), int(m[6])) for f in sorted(glob.glob(f"results/results-{p}.txt")) for l in open(f) if (m := L.match(l))]
bad = 0
def say(claim, got, want):
    global bad
    ok = all(abs(g - w) < (.5 if w == int(w) and w > 12 else .051) for g, w in zip(got, want)) and len(got) == len(want); bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {claim}: text {want}, results {[round(g, 3) for g in got]}")
mm = lambda v: [min(v), max(v)]
# documentation example
t = open("results/probe_split.txt").read().split("repeats pooled:")[1]; a = [float(x) for x in re.findall(r"([\d.]+)%", t)]
say("share of refusals inside or at the edge of a measurement, %", [a[0] + a[1]], [10.5])
d = {n: r for n, _, r, *_ in rows("order?") if n.endswith("_docs")}; say("recorded order, range over eight, %", mm(d.values()), [0.5, 11.1]); say("of these above 1%", [sum(x > 1 for x in d.values())], [7])
off = [r for g in glob.glob("results/results-*.txt") for n, l, r, *_ in rows(g[16:-4]) if "off" in n and l == .7]; say("filter off at 70% load, highest, %", [max(off)], [0.0])
# buffer rule: first runs and with the two repeated groups
rule = open("results/buf_prediction.txt").read(); full = lambda s: {x.strip().replace("/", "_") for x in s.split(",")}
want = {b: full(re.search(rf"Buffer {b}% .*?refused \d+: (.*)", rule)[1]) for b in ("50", "10")}
for b, first, again in (("50", 17, 17), ("10", 15, 17)):
    for rerun, w in ((0, first), (1, again)):
        res = {}
        for i in range(4):
            g = f"clean_buf{b}_2" if rerun and i == 2 else f"buf{b}_{i}"
            for n, _, r, *_ in rows(g):
                if "_MS_" in n: res[n.split("_", 1)[1]] = r
        say(f"buffer {b}%: classified right of {len(res)}{', two groups repeated' if rerun else ''}", [sum((r > .3) == (k in want[b]) for k, r in res.items())], [w])
# calls of 30 s removed
say("defaults without the 30 s calls, B and C, %", [r for n, _, r, *_ in sorted(rows("nt?")) if n in ("KLHcut_gw", "Kracut_gw")], [8.0, 6.9])
# capacity halved: the middle phase
c = collections.defaultdict(list)
for g in ("cap0", "cap1", "cap0r1", "cap1r1"):
    k = collections.Counter()
    for n, _, r, _, _, p in rows(g):
        k[n] += 1
        if k[n] == 2: c[n.split("_")[1]].append((r, p, g + n[:3]))
say("halved, adaptive refused, %", mm([x[0] for x in c["adapt51"]]), [29.3, 29.6]); say("halved, adaptive median ms", mm([x[1] for x in c["adapt51"]]), [139, 150]); say("halved, fixed 80 median ms", mm([x[1] for x in c["fix80"]]), [147, 178])
q = {x[2]: x[1] for x in c["fix80"]}; say("halved, fixed 160 over fixed 80, median ratio", mm([x[1] / q[x[2]] for x in c["fix160"]]), [2.1, 2.3])
# fixed 160 under overload
f = {n: p for n, l, *_, p in rows("f160") if l == 1.5}; ad = collections.defaultdict(list)
for n, l, *_, p in rows("fixed*"):
    if l == 1.5 and "adapt" in n: ad[n[:3]].append(p)
f64 = {k[:3]: v for k, v in f.items() if "64_" in k}; say("overload, fixed 160 on 64 workers, median ms", mm(f64.values()), [152, 180]); say("overload, adaptive, same interfaces, median ms", mm([x for k in f64 for x in ad[k]]), [41, 73])
say("overload, ratio of the medians", mm([f64[k] / x for k in f64 for x in ad[k]]), [2.5, 3.7])
# overload without a filter
o = [t for n, l, _, t, *_ in rows("gwover*") if "off" in n and l == 1.5]; say("timeouts with the filter off, %", mm(o), [48.9, 58.0])
# cloud example, counted period (second phase of each setting); ali1 is the discarded run (load generator 0.37 s late)
k = collections.Counter(); al = {}
for g in ("ali0", "ali0r1", "ali1r1", "ali2", "ali3", "ali4"):
    k.clear()
    for n, l, r, _, s, _ in rows(g):
        k[n] += 1; al[g, n, k[n]] = (r, s, l)
G = lambda n, i=2: sorted(v[0] for (g, m, j), v in al.items() if m == n and j == i)
for n, w in (("FME500_ali", [64.4, 84.3]), ("Kra500_ali", [8.9]), ("KLH500_ali", [6.7])): say(f"cloud example {n[:3]}, %", G(n), w)
say("cloud example A, highest, %", [max(G("snP500_ali"))], [0.8]); say("cloud example A, start, %", G("snP500_ali", 1), [10.1, 16.2]); say("cloud, changed settings, highest, %", [max(v[0] for (g, m, j), v in al.items() if m.endswith("_fix") and j == 2)], [0.0])
print("all agree" if not bad else f"{bad} do not agree")
