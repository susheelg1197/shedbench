"""Judges F1-F4. usage: judge.py RUNS.json"""
import json, math, statistics as st, sys
G = {(r["work"], r["caching"], r["depth"], r["setting"], r["seed"]): r for r in json.load(open(sys.argv[1]))}; D = range(36); S = ("wm0.02", "wm0.05", "full"); assert len(G) == 2 * 2 * 2 * 4 * 36
def ci(x): m = st.mean(x); h = 2.030 * st.stdev(x) / math.sqrt(36); return m, m - h, m + h
gain = lambda w, c, k, s: [100 * (G[w, c, k, "default", d]["seconds"] / G[w, c, k, s, d]["seconds"] - 1) for d in D]
print("| Workload | Caching | Setting | Stops, async off / on | Modelled tokens/s against the default, async off | async on | Difference |\n|---|---|---|---|---|---|---|"); M = {}; X = {}
for w in ("chat", "long"):
    for c in (False, True):
        for s in ("default",) + S:
            a, b = (ci(gain(w, c, k, s)) for k in (1, 2)); M[w, c, 1, s], M[w, c, 2, s] = a[0], b[0]; X[w, c, s] = b; stops = [st.mean(G[w, c, k, s, d]["stops"] for d in D) for k in (1, 2)]
            f = lambda v: f"{v[0]:+.1f}% ({v[1]:+.1f} to {v[2]:+.1f})" if s != "default" else "-"
            print(f"| {w} | {'on' if c else 'off'} | {s} | {stops[0]:.1f} / {stops[1]:.1f} | {f(a)} | {f(b)} | {b[0] - a[0]:+.2f} |")
print()
def say(k, ok, v): print(f"{k} {'held  ' if ok else 'FAILED'} {v}")
for k, s in (("F1", "wm0.02"), ("F2", "wm0.05")): x = [round(M[w, True, 2, s] - M[w, True, 1, s], 2) for w in ("chat", "long")]; say(k, max(map(abs, x)) <= .3, x)
x = [round(X[w, True, "wm0.02"][1], 2) for w in ("chat", "long")]; say("F3", min(x) > 0, x)
o = {(w, k): sorted(("default",) + S, key=lambda s: -M[w, False, k, s]) for w in ("chat", "long") for k in (1, 2)}; say("F4", all(o[w, 1] == o[w, 2] for w in ("chat", "long")), [o["chat", 2], o["long", 2]])
