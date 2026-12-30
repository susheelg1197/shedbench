"""Predict SHIPPED-PLAN.md: vLLM's real scheduler, blocks of 128, 2,048 tokens per step, 128 running requests, with the clock of steady_predicted.json.
usage (in vllm-kv-admission): CHAT_SETS=chat_eight.json python gpu/cpu-timing/predict_shipped.py work/src - OUT.json"""
import json, os, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict_steady as P
SETS = {"chat": (0, 1, 2, 3, 4, 6, 7, 8), "long": tuple(range(8))}


def run(j):
    P.A.SEQS, P.A.BATCH = 128, 2048
    return P.run(j)


if __name__ == "__main__":
    c = {r["work"]: r for r in json.load(open(os.path.join(P.HERE, "steady_predicted.json"))) if r["caching"]}
    J = [(w, d, s, True, tuple(c[w]["clock"]), c[w]["stretch"], 128) for w in SETS for s in ("default", "wm0.02", "wm0.05") for d in SETS[w]]
    with Pool(5) as p: R = p.map(run, J, chunksize=1)
    json.dump(R, open(P.OUT, "w")); T = {(r["work"], r["setting"], r["seed"]): r for r in R}
    for w in SETS:
        for s in ("wm0.02", "wm0.05"):
            g = [100 * (T[w, s, d]["tok_per_s"] / T[w, "default", d]["tok_per_s"] - 1) for d in SETS[w]]; h = 2.365 * st.stdev(g) / 8 ** .5
            q = [T[w, s, d]["ttft_p50"] - T[w, "default", d]["ttft_p50"] for d in SETS[w]]
            print(w, s, f"{st.mean(g):+.1f} ({st.mean(g) - h:+.1f} to {st.mean(g) + h:+.1f})", [round(x, 1) for x in g], "stops", sum(T[w, "default", d]["preemptions"] for d in SETS[w]), sum(T[w, s, d]["preemptions"] for d in SETS[w]), "median first token", round(st.mean(q), 1))
