"""Judges E1-E6 of PREDICTIONS.md from x86/, arm/ and the Mac runs in ../results. usage: python3 judge.py"""
import glob, os, re
L = re.compile(r"^(\S+)_(docs|rc500f51m51|off)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%.*lag (\d+) ms")
def read(files):
    R, lag = {}, {}
    for f in files:
        g = re.search(r"order\d", os.path.basename(f))[0]
        for l in open(f):
            m = L.match(l)
            if m:
                assert (m[1], m[2]) not in R, ("twice", m[1], m[2])
                R[m[1], m[2]] = float(m[4]); lag[g] = max(lag.get(g, 0), int(m[6]))
    return R, lag
H = os.path.dirname(os.path.abspath(__file__))
mac, _ = read(sorted(glob.glob(H + "/../results/results-order?.txt")))
for o in ("x86", "arm"):
    R, lag = read(sorted(glob.glob(f"{H}/{o}/results-order?.txt")))
    S = sorted({s for s, _ in R}); print(f"\n{o}: {len(R)} of 24 cells, services {len(S)}, worst lag per group {lag}")
    if len(R) != 24: print("INCOMPLETE, not judged"); continue
    d = {s: R[s, "docs"] for s in S}
    for s in sorted(S, key=lambda x: -d[x]): print(f"  {s}: docs {d[s]:5.2f} (Mac {mac.get((s, 'docs'), float('nan')):5.2f})  recommended {R[s, 'rc500f51m51']:.2f}  off {R[s, 'off']:.2f}")
    mean = sum(d.values()) / 8
    for k, ok, v in (("E1", all(R[s, "off"] == 0 for s in S), max(R[s, "off"] for s in S)), ("E2", all(R[s, "rc500f51m51"] <= .5 for s in S), max(R[s, "rc500f51m51"] for s in S)),
                     ("E3", max(d, key=d.get) == "snP", max(d, key=d.get)), ("E4", d["snP"] >= 7.5, d["snP"]), ("E5", 2.7 <= mean <= 5.5, round(mean, 2)), ("E6", max(lag.values()) <= 300, max(lag.values()))):
        print(" ", k, "held" if ok else "FAILED", v)
