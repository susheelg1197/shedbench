"""Judges T1-T4. usage: judge.py DIR   (DIR/<os>-tw<n>/results-tw<n>.txt)"""
import glob, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); K = {}
for l in open(H + "/calculated.txt"):
    if m := re.match(r"(T\d\d) +\S+ +([\d.]+) +([\d.]+)", l): K[m[1]] = (float(m[2]), float(m[3]))
assert len(K) == 12
L = re.compile(r"^(T\d\d)_(\w+)\s+load 0\.7\s+503\s+([\d.]+)%.*lag (\d+) ms")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = {}; lag = 0
    for f in glob.glob(f"{sys.argv[1]}/{o}-tw?/results-tw?.txt"):
        for l in open(f):
            if m := L.match(l): R[m[1], m[2]] = float(m[3]); lag = max(lag, int(m[4]))
    print(f"\n{o}: {len(R)} of 24, worst lag {lag} ms")
    if len(R) != 24: print("INCOMPLETE, not judged"); continue
    print("       share  calculated  defaults  both limits 51")
    for t in K: print(f"  {t} {K[t][1]:6.2f} {K[t][0]:10.2f} {R[t,'gw']:10.2f} {R[t,'gwFM']:10.2f}")
    q = {t: R[t, "gw"] / K[t][0] for t in K}; low = ("T01", "T10")
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    say("T1", min(q[t] for t in low) >= 1.3, {t: round(q[t], 2) for t in low})
    r = [q[t] for t in K if t not in low]; say("T2", max(abs(x - 1) for x in r) <= .25, f"ratio {min(r):.2f} to {max(r):.2f}")
    x = max(R[t, "gwFM"] for t in K); say("T3", x <= .5, x); say("T4", lag <= 300, lag)
