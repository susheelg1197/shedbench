"""Judges C1-C7 and S1-S3. usage: judge.py DIR   (DIR/<os>-<group>/results-<group>.txt, and scrape-start.raw)"""
import collections, glob, re, sys
L = re.compile(r"^(\S+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%.*lag (\d+) ms")
def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = collections.defaultdict(list); lag = {}; G = {}
    for g in [f"ali{i}" for i in range(5)] + ["start"]:
        for f in glob.glob(f"{sys.argv[1]}/{o}-{g}/results-{g}.txt"):
            for l in open(f):
                if m := L.match(l): R[m[1]].append(tuple(map(float, m.group(2, 3, 4, 5)))); G[m[1]] = g; lag[g] = max(lag.get(g, 0), int(m[6]))
    void = [g for g, x in lag.items() if x > 300]; print(f"\n{o}: worst lag ms {lag}; void {void}")
    def second(k): return None if k not in R or G[k] in void else R[k][1][1]
    h = {k: second(k) for k in ("FME500_ali", "Kra500_ali", "KLH500_ali", "snP500_ali", "XkZ500_ali", "FME500_n500", "FME500_fix", "Kra500_fix", "KLH500_fix")}; print("  counted period, % refused:", h)
    def j(k, need, test):
        v = [h[n] for n in need]; print(f"  {k} not judged") if None in v else say(k, test(v), v)
    j("C1", ["FME500_ali"], lambda v: v[0] >= 40); j("C2", ["Kra500_ali"], lambda v: 7.5 <= v[0] <= 10.5); j("C3", ["KLH500_ali"], lambda v: 5 <= v[0] <= 8)
    j("C4", ["snP500_ali", "XkZ500_ali"], lambda v: max(v) <= 1.5); j("C5", ["FME500_fix", "Kra500_fix", "KLH500_fix"], lambda v: max(v) <= .1)
    if h["KLH500_fix"] is not None: x = R["KLH500_fix"][2]; say("C6", x[3] >= 90 and x[2] == 0, x)
    say("C7", not [g for g in void if g != "start"] and len(lag) >= 5, lag)
    S = collections.defaultdict(list)
    for f in glob.glob(f"{sys.argv[1]}/{o}-start/scrape-start.raw"):
        for l in open(f):
            p = l.rstrip("\n").split(" ")
            if len(p) == 6 and p[2] and p[4]: S[p[1]].append((float(p[0]) - 5, int(p[2]), int(p[4])))
    if len(S) != 4: print("  start: not judged"); continue
    at = lambda s, t: min(s, key=lambda x: abs(x[0] - t))[1]
    w = {k: [round(100 * (at(s, b) - at(s, a)) / (560 * (b - a)), 2) for a, b in ((0, 30), (0, 120), (180, 480))] for k, s in S.items()}; print("  start, % refused in 0-30 s, 0-120 s, 180-480 s:", w)
    say("S1", all(75 <= v[0] <= 95 for k, v in w.items() if "def" in k), ""); say("S2", all(v[1] <= 5 for k, v in w.items() if "i64" in k), ""); say("S3", all(v[2] <= .1 for v in w.values()), "")
