"""Judges P1-P9 of PREDICTIONS.md. usage: judge.py DIR   (DIR/<os>-<group>/results-<group>.txt and scrape-<group>.raw)
Loss in a time span = blocked counter from scrape / expected arrivals (Poisson, so within about 1%). Load starts 5 s after scrape."""
import bisect, collections, glob, os, re, sys
L = re.compile(r"^(\w+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%.*p50\s+(\d+) p99\s+(\d+) ms.*lag (\d+) ms")
OFF = 5.0
def scrape(f):
    S = collections.defaultdict(list)
    for l in open(f):
        p = l.rstrip("\n").split(" ")
        if len(p) == 6 and p[2] and p[4]: S[p[1]].append((float(p[0]) - OFF, int(p[2]), int(p[4]), float(p[5] or 0)))
    return S
def at(s, t, k): i = bisect.bisect_right([x[0] for x in s], t) - 1; return s[max(i, 0)][k]
def loss(s, a, b, rate): return 100 * (at(s, b, 1) - at(s, a, 1)) / (rate * (b - a))
def settle(s, a, b, rate): return max([t + 10 - a for t in range(a, b, 10) if loss(s, t, t + 10, rate) >= 1], default=0)
out = collections.defaultdict(list)
def say(o, k, ok, v): out[k].append(ok); print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = collections.defaultdict(list); S = {}; lag = {}
    for g in ("healthy0", "healthy1", "step", "over", "slow"):
        for f in glob.glob(f"{sys.argv[1]}/{o}-{g}/results-{g}.txt"):
            for l in open(f):
                if m := L.match(l): R[m[1]].append((float(m[3]), float(m[4]), int(m[5]), int(m[6]))); lag[g] = max(lag.get(g, 0), int(m[7]))
            S.update(scrape(f.replace("results-", "scrape-").replace(".txt", ".raw")))
    print(f"\n{o}: arms {len(R)} of 18, worst lag ms {lag}", "VOID GROUPS: " + str([g for g, x in lag.items() if x > 300]) if any(x > 300 for x in lag.values()) else "")
    if len(R) != 18: print("INCOMPLETE, not judged"); continue
    h = {k: v[1][0] for k, v in R.items() if k.startswith("h_")}
    say(o, "P1", max(h.values()) <= .1, h)
    d = {k: (round(loss(S[k], 600, 900, 280), 1), settle(S[k], 600, 1790, 280), at(S[k], 590, 2), at(S[k], 660, 2)) for k in S if k.startswith("s_")}
    print("    step: loss % 600-900 s, seconds to settle, limit before, limit 60 s after:", d)
    e = [d["s_ewma1"], d["s_ewma2"]]
    say(o, "P2", all(80 <= x[0] <= 92 for x in e), [x[0] for x in e]); say(o, "P3", all(400 <= x[1] <= 520 for x in e), [x[1] for x in e])
    say(o, "P4", 80 <= d["s_ewmatrace"][0] <= 92, d["s_ewmatrace"]); say(o, "P5", d["s_gradient"][0] <= 5, d["s_gradient"])
    v = {k: (at(S[k], 7490, 2), R[k][2][2], R[k][2][0]) for k in S if k.startswith("o_")}
    print("    overload: limit at the end, median ms of admitted in the last 10 min, refused %:", v)
    e = [v["o_ewma1"], v["o_ewma2"]]
    say(o, "P6", all(x[0] == 1000 for x in e), [x[0] for x in e]); say(o, "P7", all(1000 <= x[1] <= 1500 for x in e), [x[1] for x in e])
    top = max(x[2] for x in S["o_gradient"] if x[0] > 330); say(o, "P8", top <= 150 and v["o_gradient"][1] <= 250, (top, v["o_gradient"][1]))
    l = {k: (R[k][1][0], at(S[k], 600, 2), next((round(x[0]) for x in S[k] if x[2] >= 45), None), round(loss(S[k], 0, 600, 44.8), 1)) for k in S if k.startswith("l_")}
    print("    slow service: refused % in the last 15 min, limit at 600 s, second when the limit reached 45, loss % in the first 10 min:", l)
    say(o, "P9", all(x[0] <= 1 for x in l.values()), {k: x[0] for k, x in l.items()})
if all(len(x) == 2 for x in out.values()) and out: print("\nheld on both machines:", sum(all(x) for x in out.values()), "of", len(out))
