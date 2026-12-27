"""Table and prediction check for trace_round.json."""
import collections, json, statistics as st
R = json.load(open("trace_round.json")); g = collections.defaultdict(dict)
for r in R: g[(r["trace"], r["arrival"], str(r["cap"]), r["rule"])][r["seed"]] = r
RULES = ["default", "wm0.02", "wm0.05", "full", "frac0.25"]
m = lambda c, r, k: st.mean(v[k] or 0 for v in g[c + (r,)].values())
rel = lambda c, r: [100 * (g[c + (r,)][s]["tok_per_step"] / g[c + ("default",)][s]["tok_per_step"] - 1) for s in range(5)]
print("| Trace, arrivals, cap | " + " | ".join(f"{r}: recomputed %, tokens/step (range)" for r in RULES) + " |"); print("|---" * 6 + "|")
C = sorted({k[:3] for k in g})
for c in C:
    print("| " + ", ".join(c) + " | " + " | ".join(f"{m(c, r, 'recomputed_pct'):.1f}, {st.mean(rel(c, r)):+.1f} ({min(rel(c, r)):+.0f}..{max(rel(c, r)):+.0f})" for r in RULES) + " |")
print()
for c in C:
    o = sorted(((round(st.mean(rel(c, r)), 1), r) for r in RULES), reverse=True)
    print(c, "default wait %.0f preempt %.0f free %.1f | full wait %.0f free %.0f" % (m(c, "default", "wait_mean"), m(c, "default", "preemptions"), m(c, "default", "free_pct"), m(c, "full", "wait_mean"), m(c, "full", "free_pct")), "order", [x[1] for x in o])
print("default recompute by window", {c: [round(g[c + ("default",)][s]["recomputed_pct"], 1) for s in range(5)] for c in C if c[2] == "exact"})
