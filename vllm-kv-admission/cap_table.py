"""Regret table and prediction check for cap_round.json."""
import collections, json, statistics as st
R = json.load(open("cap_round.json")); g = collections.defaultdict(dict)
for x in R: g[(x["workload"], x["rule"])][x["seed"]] = x
RULES = list(dict.fromkeys(x["rule"] for x in R)); MAX = [r for r in RULES if r.startswith("max")]
W = ["conv", "code", "heavy", "short", "equal"]
def T(w, rule, r, seeds): return st.mean(g[(w, rule)][s]["steps"] + r * g[(w, rule)][s]["scheduled"] for s in seeds)
S = {w: (range(5) if w != "equal" else [0]) for w in W}
for r in (0.003, 0.01, 0.03):
    tuned = min(MAX, key=lambda m: T("conv", m, r, range(5, 10)))
    print(f"\nr = {r}: limit tuned on conversation = {tuned[3:]}\n\n| Workload | best rule | default | watermark 0.02 | watermark 0.05 | tuned limit {tuned[3:]} |\n|---|---|---|---|---|---|")
    reg = {}
    for w in W:
        t = {q: T(w, q, r, S[w]) for q in RULES}; b = min(t, key=t.get); reg[w] = {q: 100 * (t[q] / t[b] - 1) for q in RULES}
        print(f"| {w} | {b} | " + " | ".join(f"+{reg[w][q]:.1f}%" for q in ("default", "wm0.02", "wm0.05", tuned)) + " |")
    four = W[:4]
    print(f"\nworst of first four: wm0.02 {max(reg[w]['wm0.02'] for w in four):.1f}, wm0.05 {max(reg[w]['wm0.05'] for w in four):.1f}, tuned {max(reg[w][tuned] for w in four):.1f}, default {max(reg[w]['default'] for w in four):.1f}")
    be = min(MAX, key=lambda m: T("equal", m, r, [0])); print("equal: best limit", be, f"beats wm0.05 by {100*(1-T('equal',be,r,[0])/T('equal','wm0.05',r,[0])):.1f}%", "| best fixed limit in hindsight over four:", min(((round(max(reg[w][m] for w in four),1), m) for m in MAX)))
