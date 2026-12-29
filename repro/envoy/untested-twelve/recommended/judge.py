"""Judges R1-R6. usage: judge.py DIR   (DIR/<os>-rt<n>/results-rt<n>.txt)"""
import collections, glob, re, sys
L = re.compile(r"^(T\d\d)_(\w+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+).*lag (\d+) ms")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = collections.defaultdict(list); lag = 0
    for f in sorted(glob.glob(f"{sys.argv[1]}/{o}-rt?/results-rt?.txt")):
        for l in open(f):
            if m := L.match(l): R[m[2], m[1]].append(tuple(map(float, m.group(3, 4, 5, 6, 7)))); lag = max(lag, int(m[8]))
    print(f"\n{o}: {len(R)} of 24, worst lag {lag} ms")
    if len(R) != 24 or any(len(v) != 3 for v in R.values()): print("INCOMPLETE, not judged"); continue
    assert all(v[1][0] == .7 and v[2][0] == 1.5 for v in R.values())
    F = [f"T{i:02d}" for i in range(12)]; low = {q: {f: R[q, f][1][1] for f in F} for q in ("rec", "med")}; use = {q: {f: R[q, f][2][3] for f in F} for q in low}
    print("       refused at 70%: rec    med | useful work at 150%: rec    med | median ms at 150%: rec    med")
    for f in F: print(f"  {f}            {low['rec'][f]:7.2f}{low['med'][f]:7.2f} |            {use['rec'][f]:10.1f}{use['med'][f]:7.1f} |         {R['rec', f][2][4]:10.0f}{R['med', f][2][4]:7.0f}")
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    x = max(low["rec"].values()); say("R1", x <= .5, x); x = max(v for f, v in low["med"].items() if f != "T01"); say("R2", x <= .5, x)
    say("R3", low["med"]["T01"] > low["rec"]["T01"], (low["med"]["T01"], low["rec"]["T01"])); x = min(use["rec"].values()); say("R4", x >= 90, x)
    x = use["rec"]["T01"] - use["med"]["T01"]; say("R5", x >= 3, round(x, 1)); say("R6", lag <= 300, lag)
