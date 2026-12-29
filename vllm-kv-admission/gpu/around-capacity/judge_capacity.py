"""Judges N1-N6. usage: judge_capacity.py OUT.json"""
import json, math, statistics as st, sys
G = {(r["load"], r["work"], r["seed"], r["setting"]): r for r in json.load(open(sys.argv[1]))}
sets = sorted({k[2] for k in G}); n = len(sets); assert len(G) == 4 * 2 * n * 3
t = {40: 2.023}.get(n, 2.1); R = {}
print("| Load | Workload | Watermark | Sets with stops: default, watermark | Stops per set | Same schedule | Tokens/s | Mean first token, s | Median first token, s | Longest pause, s |\n|---|---|---|---|---|---|---|---|---|---|")
for l in (.85, 1.0, 1.1, 1.2):
    for w in ("chat", "long"):
        for s in ("wm0.02", "wm0.05"):
            a = [G[l, w, d, "default"] for d in sets]; b = [G[l, w, d, s] for d in sets]
            def ci(f): x = [f(p, q) for p, q in zip(a, b)]; m = st.mean(x); h = t * st.stdev(x) / math.sqrt(n); return m, m - h, m + h
            g = ci(lambda p, q: 100 * (q["tok_per_s"] / p["tok_per_s"] - 1)); base = st.mean(p["ttft_mean"] for p in a); f = ci(lambda p, q: q["ttft_mean"] - p["ttft_mean"])
            R[l, w, s] = dict(g=g, f=f, fp=[100 * x / base for x in f]); med = ci(lambda p, q: q["ttft_p50"] - p["ttft_p50"]); pa = ci(lambda p, q: q["pause_max"] - p["pause_max"])
            same = sum(all(p[k] == q[k] for k in ("tok_per_s", "ttft_mean", "steps", "pause_max")) for p, q in zip(a, b))
            print(f"| {l} | {w} | {s[2:]} | {sum(p['preemptions'] > 0 for p in a)}, {sum(q['preemptions'] > 0 for q in b)} of {n} | {st.mean(p['preemptions'] for p in a):.1f}, {st.mean(q['preemptions'] for q in b):.1f} | {same} of {n} | {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}) | {base:.2f} {f[0]:+.3f} ({f[1]:+.3f} to {f[2]:+.3f}) | {st.mean(p['ttft_p50'] for p in a):.2f} {med[0]:+.3f} | {st.mean(p['pause_max'] for p in a):.2f} {pa[0]:+.2f} |")
def say(k, ok, v): print(f"{k} {'held  ' if ok else 'FAILED'} {v}")
two = lambda l, f, k=0: [round(R[l, w, "wm0.02"][f][k], 2) for w in ("chat", "long")]
x = two(.85, "g"); say("N1", max(map(abs, x)) <= .3, x); x = two(.85, "fp"); say("N2", max(x) <= 3, x)
x = two(1.0, "g") + two(1.1, "g"); say("N3", min(x) >= -.3, x); x = two(1.0, "fp"); say("N4", max(x) <= 5, x)
x = two(1.2, "g", 1); say("N5", min(x) > 0, f"lower ends {x}"); x = [round(R[1.0, w, "wm0.05"]["fp"][0] - R[1.0, w, "wm0.02"]["fp"][0], 2) for w in ("chat", "long")]; say("N6", min(x) > 0, x)
