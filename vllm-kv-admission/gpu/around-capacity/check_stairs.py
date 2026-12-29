"""How far off is the modelled clock near capacity? The T4's chat runs at 0.85 and 1.0 (caching off, ../steady/results/chat.jsonl) replayed with the same requests.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/around-capacity/check_stairs.py work/src"""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); CPU = os.path.join(HERE, "..", "cpu-timing"); sys.path[:0] = [CPU, os.getcwd()]
if __name__ == "__main__": os.environ["XC"] = sys.argv[1]
sys.argv = ["x", "steady", os.environ["XC"], "-"]
text = open(os.path.join(CPU, "predict_steady.py")).read().split('if __name__ == "__main__":')[0]
assert text.count('"above"') == 1
FIT = json.load(open(os.path.join(HERE, "..", "prefix-caching", "stairs_fit.json"))); FIT["chat"] = FIT["steady"]     # recorded T4 steps


def step_s(w, n, m):
    F, G = FIT[w]
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


A1, B1 = "clock[0] += ca + cb * x + cc * (sum(n) - x)", "o1 = sum(v == 1 for v in n); clock[0] += step_s(work, o1, sum(n) - o1)"
assert text.count(A1) == 1
exec(text.replace(A1, B1).replace('"above"', "NOW[0]").replace('os.path.join(HERE, "chat_windows.json")', 'os.path.join(CPU, "chat_windows.json")'))
NOW = [None]; W = ("default", "wm0.02", "wm0.05"); M = {}
for l in open(os.path.join(HERE, "..", "steady", "results", "chat.jsonl")):
    r = json.loads(l)
    if r["phase"] == "main": M[r["load"], r["seed"], r["setting"]] = r


def job(k):
    NOW[0] = k[0]
    return k, run(("chat", k[1], k[2], False, (15.38e-3, 1.205e-3, .287e-3), 1, 16))


if __name__ == "__main__":
    K = [k for k in M if k[0] in ("below", "near") and k[2] in W]
    with Pool(6) as p: P = dict(p.map(job, K, chunksize=1))
    print("| Load | Set | Setting | Tokens/s: GPU, replay | Mean first token, s: GPU, replay | Stops: GPU, replay |\n|---|---|---|---|---|---|")
    for k in sorted(K): print(f"| {S.LOADS[k[0]]} | {k[1]} | {k[2]} | {M[k]['tok_per_s']:.1f}, {P[k]['tok_per_s']:.1f} | {M[k]['ttft_mean']:.2f}, {P[k]['ttft_mean']:.2f} | {M[k]['preemptions']}, {P[k]['preemptions']} |")
    for s in W[1:]:
        for l in ("below", "near"):
            q = [(l, d) for d in range(3) if (l, d, s) in M]
            if q: print(l, s, "change of the mean first token, s, GPU | replay:", [round(M[l, d, s]["ttft_mean"] - M[l, d, "default"]["ttft_mean"], 2) for _, d in q], [round(P[l, d, s]["ttft_mean"] - P[l, d, "default"]["ttft_mean"], 2) for _, d in q],
                        "| tokens/s %:", [round(100 * (M[l, d, s]["tok_per_s"] / M[l, d, "default"]["tok_per_s"] - 1), 1) for _, d in q], [round(100 * (P[l, d, s]["tok_per_s"] / P[l, d, "default"]["tok_per_s"] - 1), 1) for _, d in q])
