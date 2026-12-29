"""Judges G1-G4. usage: judge.py DIR   (DIR/<os>-<run>/results-fg.txt)"""
import re, sys
L = re.compile(r"^([FG]_\w+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+).*lag (\d+) ms")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = {}; lag = 0
    for n in (1, 2, 3):
        for l in open(f"{sys.argv[1]}/{o}-{n}/results-fg.txt"):
            if m := L.match(l): R.setdefault((m[1], n), []).append(tuple(map(float, m.group(2, 3, 4, 5, 6)))); lag = max(lag, int(m[7]))
    assert len(R) == 12 and all(len(v) == 3 and v[1][0] == .7 and v[2][0] == 1.5 for v in R.values()), "incomplete"
    print(f"\n{o}, three runs, worst lag {lag} ms")
    low = {a: [R[a, n][1][1] for n in (1, 2, 3)] for a in ("F_rec", "G_rec", "F_med", "G_med")}; use = {a: [R[a, n][2][3] for n in (1, 2, 3)] for a in low}
    for a in low: print(f"  {a}  refused at 70%: {low[a]}   useful work at 150%: {use[a]}")
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    x = max(low["F_rec"] + low["G_rec"]); say("G1", x <= .5, x); x = min(use["F_rec"] + use["G_rec"]); say("G2", x >= 95, x)
    x = max(low["F_med"] + low["G_med"]); say("G3", x <= .5, x); say("G4", lag <= 300, lag)
