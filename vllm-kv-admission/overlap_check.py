"""Does the tuned limit change without the overlapping trace windows? conv 5 overlaps conv 0 (505 of 512 requests),
conv 2 overlaps conv 1 (320), code 3 overlaps code 0 (488). Worst gap in % to the best setting over four workloads."""
import collections, json, pathlib, statistics as st
g = collections.defaultdict(dict)
for x in json.load(open(pathlib.Path(__file__).with_name("cap_round.json"))): g[x["workload"], x["rule"]][x["seed"]] = x
RU = list(dict.fromkeys(k[1] for k in g)); MAX = [r for r in RU if r.startswith("max")]
T = lambda w, q, r, S: st.mean(g[w, q][s]["steps"] + r * g[w, q][s]["scheduled"] for s in S)
for r in (.003, .01, .013, .019, .023, .03):
    print("r =", r)
    for name, tune, fair in (("published", (5, 6, 7, 8, 9), False), ("tuned without 5", (6, 7, 8, 9), False), ("no overlap at all", (6, 7, 8, 9), True)):
        tn = min(MAX, key=lambda m: T("conv", m, r, tune)); reg = {}
        for w in ("conv", "code", "heavy", "short"):
            S = {"conv": (0, 1, 3, 4), "code": (0, 1, 2, 4)}.get(w, range(5)) if fair else range(5)
            b = min(T(w, q, r, S) for q in RU)
            for q in ("default", "wm0.02", "wm0.05", tn): reg.setdefault(q, []).append(100 * (T(w, q, r, S) / b - 1))
        print(f"  {name:18} {tn:6}", " ".join(f"{q} {max(v):.1f}" for q, v in reg.items()))
print("full time model of regret_full_model.py")
def F(w, q, f, S):
    one = lambda x: f[0] * x["steps"] + f[1] * x["tok_per_step"] * x["steps"] + f[2] * (x["scheduled"] - x["tok_per_step"] * x["steps"])
    return st.mean(one(g[w, q][s]) for s in S)
for n, f in {"long fit": (15.78, 1.021, .156), "chat fit": (15.38, 1.205, .287), "both": (17.76, .583, .415)}.items():
    for name, tune, fair in (("published", (5, 6, 7, 8, 9), False), ("no overlap at all", (6, 7, 8, 9), True)):
        tn = min(MAX, key=lambda m: F("conv", m, f, tune)); reg = {}
        for w in ("conv", "code", "heavy", "short"):
            S = {"conv": (0, 1, 3, 4), "code": (0, 1, 2, 4)}.get(w, range(5)) if fair else range(5)
            b = min(F(w, q, f, S) for q in RU)
            for q in ("default", "wm0.02", "wm0.05", tn): reg.setdefault(q, []).append(100 * (F(w, q, f, S) / b - 1))
        print(f"  {n:9} {name:18}", " ".join(f"{q} {max(v):.1f}" for q, v in reg.items()))
