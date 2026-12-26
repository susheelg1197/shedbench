"""Table and prediction check for round2.json."""
import collections, json, statistics as st
R = json.load(open("round2.json")); g = collections.defaultdict(dict)
for r in R: g[(r["blocks"], r["load"], r["kind"], r["slack"], r["rule"])][r["seed"]] = r
RULES = ["default", "wm0.02", "wm0.05", "full", "frac0.25"]
m = lambda c, ru, k: st.mean(v[k] or 0 for v in g[c + (ru,)].values())
def rel(c, ru): return [100 * (g[c + (ru,)][s]["tok_per_step"] / g[c + ("default",)][s]["tok_per_step"] - 1) for s in range(5)]
print("| Pool, load | Mix, cap | " + " | ".join(f"{r}: recomputed %, tokens/step" for r in RULES) + " |"); print("|---" * (len(RULES) + 2) + "|")
cells = sorted({k[:4] for k in g}, key=str)
for c in cells:
    print(f"| {c[0]}, {'burst' if c[0] != 2048 else c[1]} | {c[2]}, {c[3]} | " + " | ".join(f"{m(c, r, 'recomputed_pct'):.1f}, {st.mean(rel(c, r)):+.1f}%" for r in RULES) + " |")
print()
burst = [c for c in cells if c[0] != 2048]
for c in burst:
    if c[3] == "1x": print("Q1", c[:3], "wm0.05 cut", round(100 * (1 - m(c, "wm0.05", "recomputed_pct") / m(c, "default", "recomputed_pct")), 1))
print("Q2 wm0.05 cost half/double", {(b, k): round(st.mean(rel((b, .9, k, "1x"), "wm0.05")), 1) for b in (1024, 4096) for k in ("short", "heavy")}, "worst seed", round(min(min(rel(c, "wm0.05")) for c in cells), 1))
print("Q3/Q4 full 1x heavy", {b: round(st.mean(rel((b, .9, "heavy", "1x"), "full")), 1) for b in (1024, 4096)})
print("Q5 load .7", {(c[2], c[3], r): round(st.mean(rel(c, r)), 1) for c in cells if c[1] == .7 for r in RULES[1:] if abs(st.mean(rel(c, r))) > 3})
print("Q6 load 1.1, 4x", {k: sorted(((round(st.mean(rel((2048, 1.1, k, '4x'), r)), 1), r) for r in RULES), reverse=True) for k in ("short", "heavy")})
print("Q7 wm0.05 recompute, half pool", {k: round(m((1024, .9, k, "1x"), "wm0.05", "recomputed_pct"), 1) for k in ("short", "heavy")})
