"""Judges D1-D5. usage: judge_code_capacity.py OUT.json"""
import json, math, statistics as st, sys
G = {(r["load"], r["seed"], r["setting"]): r for r in json.load(open(sys.argv[1]))}; D = sorted({k[1] for k in G}); L = (.85, 1.0, 1.1, 1.3); assert len(D) == 11 and len(G) == 4 * 11 * 3
def ci(x): m = st.mean(x); h = 2.228 * st.stdev(x) / math.sqrt(11); return m, m - h, m + h
R = {}
print("| Load | Watermark | Stops per set: default, watermark | Tokens/s | Mean first token, s: default, change | Median, change | 99th percentile, change | Longest pause, s: default, change |\n|---|---|---|---|---|---|---|---|")
for l in L:
    for s in ("wm0.02", "wm0.05"):
        a = [G[l, d, "default"] for d in D]; b = [G[l, d, s] for d in D]; g = ci([100 * (q["tok_per_s"] / p["tok_per_s"] - 1) for p, q in zip(a, b)]); m = lambda k: st.mean(p[k] for p in a); c = lambda k: ci([q[k] - p[k] for p, q in zip(a, b)])
        f = c("ttft_mean"); R[l, s] = g[0], 100 * f[0] / m("ttft_mean")
        print(f"| {l} | {s[2:]} | {m('preemptions'):.1f}, {st.mean(q['preemptions'] for q in b):.1f} | {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}) | {m('ttft_mean'):.2f}, {f[0]:+.3f} ({f[1]:+.3f} to {f[2]:+.3f}) | {c('ttft_p50')[0]:+.3f} | {c('ttft_p99')[0]:+.3f} | {m('pause_max'):.2f}, {c('pause_max')[0]:+.2f} |")
def say(k, ok, v): print(f"{k} {'held  ' if ok else 'FAILED'} {v}")
r = lambda *x: [round(v, 2) for v in x]
x = r(R[.85, "wm0.02"][0]); say("D1", abs(x[0]) <= .3, x); x = r(R[.85, "wm0.02"][1], R[1.0, "wm0.02"][1]); say("D2", max(x) <= 3, x)
x = r(R[1.1, "wm0.02"][0], R[1.3, "wm0.02"][0]); say("D3", min(x) >= -.5, x); x = r(R[1.3, "wm0.05"][0]); say("D4", x[0] >= -1, x); x = r(R[1.3, "wm0.02"][1]); say("D5", x[0] <= 2, x)
