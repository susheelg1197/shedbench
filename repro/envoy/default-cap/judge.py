"""python3 judge.py RAW_FOLDER : reads results-cap*.txt in one subfolder per run and judges C1 to C7."""
import collections, glob, re, sys
P = re.compile(r"^(\S+)_(raised|default|recdefault|rec)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+) p99\s+(\d+) ms\s+n (\d+)\s+lag (\d+)")
D = collections.defaultdict(list); files = sorted(glob.glob(sys.argv[1] + "/*/results-cap*.txt"))
for f in files:
    run = f.split("/")[-2]
    for l in open(f):
        m = P.match(l)
        if m: D[run, m[2]].append((float(m[3]), *map(float, m.groups()[3:])))
runs = sorted({r for r, _ in D}); print(len(files), "files,", len(runs), "runs, largest lag", max(x[7] for v in D.values() for x in v), "ms")
assert all(len(v) == 3 and [x[0] for x in v] == [.7, 1.5, .7] for v in D.values()), "phases missing"
over = lambda arm: [D[r, arm][1] for r in runs]
print("\n| Arm at 150% | refused % | timed out % | useful work % | median ms | 99th percentile ms |\n|---|---|---|---|---|---|")
for a in ("raised", "default", "rec", "recdefault"):
    print(f"| {a} | " + " | ".join(f"{min(x[i] for x in over(a)):g} to {max(x[i] for x in over(a)):g}" for i in range(1, 6)) + " |")
print("\nrefused at 70%, both phases:", {a: (min(D[r, a][k][1] for r in runs for k in (0, 2)), max(D[r, a][k][1] for r in runs for k in (0, 2))) for a in ("raised", "default", "rec", "recdefault")})
al = lambda name, ok: print(name, "HELD" if all(ok) else "FAILED", f"{sum(ok)} of {len(ok)}")
al("C1", [x[2] >= 40 for x in over("raised")]); al("C2", [x[2] < 1 for x in over("default")]); al("C3", [28 <= x[1] <= 36 for x in over("default")])
al("C4", [x[3] >= 95 for x in over("default")]); al("C5", [1000 <= x[4] <= 3000 for x in over("default")]); al("C6", [x[4] < 300 for x in over("rec")])
al("C7", [abs(D[r, "rec"][k][1] - D[r, "recdefault"][k][1]) <= 1 for r in runs for k in range(3)])
