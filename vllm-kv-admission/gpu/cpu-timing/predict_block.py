"""Predict BLOCK-PLAN.md: vLLM's real scheduler with the clock of steady_predicted.json. usage (in vllm-kv-admission): python gpu/cpu-timing/predict_block.py VLLM_SRC - OUT.json (CHAT_SETS=chat_eight.json)"""
import json, os, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict_steady as P
I = (0, 1, 2, 3, 4, 6, 7, 8)
if __name__ == "__main__":
    c = {r["seed"]: r for r in json.load(open(os.path.join(P.HERE, "steady_predicted.json"))) if r["work"] == "chat" and r["caching"]}[0]
    J = [("chat", d, s, True, tuple(c["clock"]), c["stretch"], b) for b in (32, 128) for s in ("default", "wm0.02", "wm0.05") for d in I]
    with Pool(5) as p: R = [dict(r, block=j[6]) for j, r in zip(J, p.map(P.run, J, chunksize=1))]
    json.dump(R, open(P.OUT, "w")); T = {(r["block"], r["setting"], r["seed"]): r["tok_per_s"] for r in R}
    for b in (32, 128):
        for s in ("wm0.02", "wm0.05"):
            g = [100 * (T[b, s, d] / T[b, "default", d] - 1) for d in I]; h = 2.365 * st.stdev(g) / 8 ** .5; print(b, s, f"{st.mean(g):+.1f} ({st.mean(g) - h:+.1f} to {st.mean(g) + h:+.1f})", [round(x, 1) for x in g])
    for s in ("wm0.02", "wm0.05"):
        e = [100 * (T[128, s, d] / T[128, "default", d] - T[32, s, d] / T[32, "default", d]) for d in I]; h = 2.365 * st.stdev(e) / 8 ** .5; print("128 minus 32", s, f"{st.mean(e):+.1f} ({st.mean(e) - h:+.1f} to {st.mean(e) + h:+.1f})")
