"""Judges PREDICTIONS-single-runs.md. usage: judge_single.py DIR   (DIR/<os>-<group>/results-<group>.txt)"""
import collections, glob, os, re, sys
L = re.compile(r"^(\S+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+).*lag (\d+) ms")
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
def read(files):
    R = collections.defaultdict(list); lag = {}
    for f in files:
        g = re.search(r"results-(\w+)\.txt", f)[1]
        for l in open(f):
            if m := L.match(l): R[m[1]].append((float(m[2]), float(m[3]), float(m[5]))); lag[g] = max(lag.get(g, 0), int(m[7]))
    return R, lag
G = [f"wrong{i}" for i in range(6)] + [f"gw{i}" for i in range(6)]
P, _ = read([f"{H}/results-{g}.txt" for g in G])
C = {}
for l in open(f"{H}/probe_cost.txt"):
    w = l.split()
    if len(w) == 5 and w[1:3] == ["3", "50"]: C[w[0]] = float(w[4])
S7 = ("qZB", "VMy", "z83", "XkZ", "snP", "KLH", "Kra")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R, lag = read([f for g in G for f in glob.glob(f"{sys.argv[1]}/{o}-{g}/results-{g}.txt")])
    print(f"\n{o}: {len(R)} of {len(P)} settings; worst lag {max(lag.values(), default=0)} ms; void {[g for g, x in lag.items() if x > 300]}")
    if set(R) != set(P) or any(len(R[k]) != len(P[k]) for k in P): print("INCOMPLETE, not judged"); continue
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    d = {k: (R[k][0][1], P[k][0][1]) for k in sorted(P) if "128_fix" in k}
    say("W1", all(abs(a - b) <= 2 for a, b in d.values()), f"new, published: {d}")
    a = {k: (R[k][0][1], R[k][2][2]) for k in P if "128_adapt" in k}; say("W2", all(x <= 1.5 and y >= 88 for x, y in a.values()), a)
    b = {k: max(R[k][0][1], R[k][3][1]) for k in P if re.search(r"[a-zA-Z]32_", k)}; say("W3", max(b.values()) <= .5, f"largest {max(b.values())}")
    c = {k: R[k][2][2] for k in b}; say("W4", min(c.values()) >= 95, f"smallest {min(c.values())}")
    for n, t in (("G1", "gw"), ("G2", "gwF")):
        e = {s: (R[f"{s}_{t}"][0][1], C[s], P[f"{s}_{t}"][0][1]) for s in S7}; say(n, all(abs(x / y - 1) <= .2 for x, y, _ in e.values()), f"new, calculated, published: {e}")
    f = {s: R[f"{s}_gwFM"][0][1] for s in S7}; say("G3", max(f.values()) <= .2, f); say("V ", max(lag.values()) <= 300, lag)
