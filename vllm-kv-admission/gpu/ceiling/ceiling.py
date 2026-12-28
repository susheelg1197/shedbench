"""How much could ANY rule for starting requests gain in our bursts, prefix caching on? Needs only the request lengths and the replay's counts.
Volume bound: a request with prompt p and answer o must hold ceil((p+k)/32) blocks in the step that computes answer token k+1, k = 0..o-1.
Each step offers at most 1,024 blocks and each running request makes one token per step, so no rule finishes in fewer steps than volume / pool,
nor in fewer than the longest answer, nor computes fewer tokens than prompt + answer. Holds for every rule that keeps a running request's cache on the GPU.
Time of a step on the T4: a + b x answer tokens + c x other tokens (cpu_clock.py, with c raised as in SENSITIVITY.md)."""
import json, math, os
H = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(H + "/../cpu-timing/cases_default.json"))
FIT = {"long": (15.78e-3, 1.021e-3, 0.156e-3 * 1.32), "chat": (15.38e-3, 1.205e-3, 0.287e-3 * 1.05), "code": (15.38e-3, 1.205e-3, 0.287e-3 * 1.05)}
BS, POOL, BATCH = 32, 1024, 8192
M = {}
print("| Case | Steps: least possible | default | 2% | 5% | Extra seconds over the least possible: default | 2% | 5% | Any rule could gain over the default at most | 5% gained | Any rule over 5% at most |\n|---|---|---|---|---|---|---|---|---|---|---|")
for k, v in C.items():
    w = k.split("-")[0]; a, b, c = FIT[w]; q = v["requests"]; e = v["expected"]
    vol = sum(sum(math.ceil((p + j) / BS) for j in range(o)) for p, o in q)
    out, need = sum(o for _, o in q), sum(p + o - 1 for p, o in q)
    least = max(math.ceil(vol / POOL), max(o for _, o in q), math.ceil(need / BATCH))
    T = lambda steps, sched: a * steps + b * out + c * (sched - out + 0)
    best = T(least, need)
    t = {s: T(e[s + "|on"][1], e[s + "|on"][2]) for s in ("default", "wm0.02", "wm0.05")}
    g = lambda x, y: 100 * (x / y - 1)
    M.setdefault(w, []).append([g(t["default"], best), g(t["default"], t["wm0.05"]), g(t["wm0.05"], best), g(t["wm0.02"], best)])
    print(f"| {k} | {least} | {e['default|on'][1]} | {e['wm0.02|on'][1]} | {e['wm0.05|on'][1]} | " + " | ".join(f"{g(t[s], best):.1f}%" for s in t) + f" | {M[w][-1][0]:.1f}% | {M[w][-1][1]:.1f}% | {M[w][-1][2]:.1f}% |")
for w, x in M.items(): print(w, "mean: any rule over default at most %.1f%%, 5%% gained %.1f%%, any rule over 5%% at most %.1f%%, over 2%% at most %.1f%%" % tuple(sum(y) / len(x) for y in zip(*x)))
