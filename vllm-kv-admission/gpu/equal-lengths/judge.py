"""Judges E1-E8. usage: judge.py SWEEP.json"""
import json, statistics as st, sys
G = {(r["caching"], r["blocks"], r["rule"]): r for r in json.load(open(sys.argv[1]))}; B = range(1600, 2401, 8); assert len(G) == 2 * 102 * 4
# Clock from ukisaru's median seconds per pass: 117.773 (default, 1,936 blocks) and 111.905 (their reservation); the third, 113.593 (default, 1,716), is the check.
a, b, c = G[False, 1936, "default"], G[False, 1936, "full"], G[False, 1716, "default"]
assert a["steps"] == b["steps"] == 790; TOK = (117.773 - 111.905) / (a["tokens"] - b["tokens"]); STEP = (111.905 - TOK * b["tokens"]) / b["steps"]
sec = lambda r: STEP * r["steps"] + TOK * r["tokens"]
print(f"clock: {1000 * STEP:.1f} ms per step (with its answer tokens), {1000 * TOK:.4f} ms per token computed; check on the third setting: {sec(c):.2f} s against 113.59 measured ({100 * (sec(c) / 113.593 - 1):+.1f}%)\n")
print("| Cache, blocks | Setting | Running | Stops | Steps | Tokens computed | Modelled time against the default |\n|---|---|---|---|---|---|---|")
for n in (1716, 1936):
    for s in ("default", "wm0.02", "wm0.05", "full"): r = G[False, n, s]; print(f"| {n:,} | {s} | {r['running']} | {r['stops']} | {r['steps']} | {r['tokens']:,} | {100 * (sec(r) / sec(G[False, n, 'default']) - 1):+.1f}% |")
print("\n| Caching | Setting | Stops per size | Sizes with a stop | Time against the default: mean, best, worst | Slower than the default by over 0.1% |\n|---|---|---|---|---|---|"); M = {}; S = {}
for k in (False, True):
    for s in ("default", "wm0.02", "wm0.05", "full"):
        x = [100 * (sec(G[k, n, s]) / sec(G[k, n, "default"]) - 1) for n in B]; M[k, s] = st.mean(x); S[k, s] = sum(G[k, n, s]["stops"] for n in B)
        print(f"| {'on' if k else 'off'} | {s} | {S[k, s] / 101:.1f} | {sum(G[k, n, s]['stops'] > 0 for n in B)} of 101 | {M[k, s]:+.2f}%, {min(x):+.1f}%, {max(x):+.1f}% | {sum(v > .1 for v in x)} |")
print()
def say(k, ok, v): print(f"{k} {'held  ' if ok else 'FAILED'} {v}")
same = lambda p, q: all(p[f] == q[f] for f in ("steps", "tokens", "stops", "running")); w = G[False, 1936, "wm0.02"]; say("E1", w["stops"] == 0 and same(w, b), [w["stops"], w["steps"], w["tokens"]])
say("E2", G[False, 1716, "wm0.02"]["stops"] == c["stops"], [c["stops"], G[False, 1716, "wm0.02"]["stops"]]); x = 100 * (sec(G[False, 1716, "wm0.05"]) / sec(c) - 1); say("E3", x > 0, round(x, 2))
x = 100 * (1 - S[False, "wm0.02"] / S[False, "default"]); say("E4", x >= 80, round(x, 1)); say("E5", -2.5 <= M[False, "wm0.02"] <= -.5, round(M[False, "wm0.02"], 2))
x = M[False, "full"] - M[False, "wm0.02"]; say("E6", -.5 <= x <= 0, round(x, 2)); x = M[False, "wm0.05"] - M[False, "wm0.02"]; say("E7", abs(x) <= .5, round(x, 2)); say("E8", abs(M[True, "wm0.02"]) < abs(M[False, "wm0.02"]) / 2, [round(M[True, "wm0.02"], 2), round(M[False, "wm0.02"], 2)])
