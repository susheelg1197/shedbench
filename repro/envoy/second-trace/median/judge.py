"""Judges M1-M6. usage: judge.py DIR   (DIR/<os>-med<n>/results-med<n>.txt)"""
import collections, glob, re, sys
L = re.compile(r"^(F\d)_(\w+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+).*lag (\d+) ms")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = collections.defaultdict(list); lag = 0
    for f in sorted(glob.glob(f"{sys.argv[1]}/{o}-med?/results-med?.txt")):
        for l in open(f):
            if m := L.match(l): R[m[2], m[1]].append(tuple(map(float, m.group(3, 4, 5, 6, 7)))); lag = max(lag, int(m[8]))
    print(f"\n{o}: {len(R)} of 24, worst lag {lag} ms")
    if len(R) != 24 or any(len(v) != 3 for v in R.values()): print("INCOMPLETE, not judged"); continue
    F = [f"F{i}" for i in range(1, 9)]; low = {q: {f: R[q, f][1][1] for f in F} for q in ("rec", "med", "medlow")}; use = {q: {f: R[q, f][2][3] for f in F} for q in low}
    assert all(R[k][1][0] == .7 and R[k][2][0] == 1.5 for k in R)
    print("      refused at 70%: rec    med  medlow | useful work at 150%: rec    med  medlow | median ms at 150%: rec  med  medlow")
    for f in F: print(f"  {f}            " + " ".join(f"{low[q][f]:7.2f}" for q in low) + "  |              " + " ".join(f"{use[q][f]:7.1f}" for q in low) + "  |      " + " ".join(f"{R[q, f][2][4]:6.0f}" for q in low))
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    x = max(low["med"].values()); say("M1", x <= .5, x); x = max(low["medlow"].values()); say("M2", x <= 1, x)
    x = min(low["rec"]["F7"], low["rec"]["F8"]); say("M3", x > .5, x); x = min(use["med"].values()); say("M4", x >= 88, x)
    n = sum(abs(use["med"][f] - use["rec"][f]) <= 5 for f in F); say("M5", n >= 7, f"{n} of 8"); say("M6", lag <= 300, lag)
