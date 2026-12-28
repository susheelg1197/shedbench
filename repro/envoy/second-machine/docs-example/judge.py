"""Judges D1-D4. usage: judge.py DIR   (DIR/<os>-<group>/results-<group>.txt)"""
import glob, re, sys
L = re.compile(r"^(\w+)_n(50|500)\s+load [\d.]+\s+503\s+([\d.]+)%.*lag (\d+) ms")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = {}; lag = 0
    for f in sorted(glob.glob(f"{sys.argv[1]}/{o}-docs?/results-docs?.txt")):
        for l in open(f):
            if m := L.match(l): assert (m[1], m[2]) not in R; R[m[1], m[2]] = float(m[3]); lag = max(lag, int(m[4]))
    print(f"\n{o}: {len(R)} of 16, worst lag {lag} ms")
    if len(R) != 16: print("INCOMPLETE, not judged"); continue
    S = sorted({s for s, _ in R}, key=lambda s: -R[s, "50"]); mean = {n: sum(R[s, n] for s in S) / 8 for n in ("50", "500")}
    for s in S: print(f"  {s}: 50 samples {R[s, '50']:5.2f}   500 samples {R[s, '500']:.2f}")
    hi = max(R[s, "500"] for s in S)
    for k, ok, v in (("D1", hi <= .5, hi), ("D2", 2.7 <= mean["50"] <= 5.5, round(mean["50"], 2)), ("D3", mean["500"] < mean["50"] / 10, round(mean["500"], 3)), ("D4", lag <= 300, lag)): print(" ", k, "held" if ok else "FAILED", v)
