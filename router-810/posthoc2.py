"""After the fact: paired differences by seed, and the delayed gauge against no gauge at all."""
import json, statistics as st
from concurrent.futures import ProcessPoolExecutor
import sim2
D = json.load(open("results2.json"))
def runs(rule, **kw):
    kw["dist"] = ["exp", kw["dist"]]
    return next(d["runs"] for d in D if d["rule"] == rule and d["args"] == kw)
def f(j):
    R, m, s = j; o = sim2.simulate("local", R=R, dist=("exp", m), seed=s); return j, o["refused"], o["unused"]
def d(a, b, k):
    x = [p[k] - q[k] for p, q in zip(a, b)]
    return f"{st.mean(x):+.1f} ({sum(v < 0 for v in x)} of {len(x)} seeds lower)"
if __name__ == "__main__":
    with ProcessPoolExecutor() as ex:
        loc = {j: (a, b) for j, a, b in ex.map(f, [(R, m, s) for R in (2, 4) for m in (.5, 4.0) for s in range(20)])}
    for m in (.5, 4.0):
        for R in (2, 4):
            L = [dict(refused=loc[R, m, s][0], unused=loc[R, m, s][1]) for s in range(20)]
            print(f"\n{R} routers, {m} s requests; no gauge: refused {st.mean(x['refused'] for x in L):.1f}, unused {st.mean(x['unused'] for x in L):.1f}")
            for rule in ("rfc", "netmin"):
                a, b = runs(rule, R=R, dist=m, late=0), runs(rule, R=R, dist=m, late=.1)
                for k in ("refused", "unused"):
                    print(f"  {rule:7}{k:8} exact minus 0.1 s late {d(a, b, k)}; 0.1 s late minus no gauge {d(b, L, k)}")
            a, b = runs("netmin", R=R, dist=m, late=0), runs("rfc", R=R, dist=m, late=0)
            print("  exact count, netmin minus rfc: refused", d(a, b, "refused"), "; unused", d(a, b, "unused"))
