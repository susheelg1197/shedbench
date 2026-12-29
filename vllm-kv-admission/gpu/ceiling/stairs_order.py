"""Same bursts in another order, vLLM's scheduler, caching on, priced with the T4's recorded steps (STAIRS-ORDER.md).
usage (in vllm-kv-admission): VENV/python gpu/ceiling/stairs_order.py VLLM_SRC gpu/prefix-caching/stairs_fit.json OUT.json"""
import json, os, random, sys
from multiprocessing import Pool
sys.path[:0] = [os.getcwd(), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prefix-caching")]
if __name__ == "__main__": os.environ["XG"] = json.dumps(sys.argv[1:4])
import stairs_gpu as G  # noqa: E402
ORIG = G.R.requests


def job(a):
    w, d, order, s = a
    def req(work, seed, n):
        q = list(ORIG(work, seed, n))
        if order == "longest first": return sorted(q, key=lambda x: -x[1])
        if order == "shortest first": return sorted(q, key=lambda x: x[1])
        return q if order == "as sent" else random.Random(int(order)).sample(q, len(q))
    G.R.requests = req
    return [w, d, order, s, *G.job((True, w, s, d))[4:]]


if __name__ == "__main__":
    S = ("default", "wm0.02", "wm0.05"); O = ["as sent", "longest first", "shortest first"] + [str(k) for k in range(10)]
    with Pool(4) as p: X = p.map(job, [(w, d, o, s) for w in ("long", "chat") for d in range(3) for o in O for s in S], chunksize=1)
    json.dump(X, open(G.OUT, "w")); T = {tuple(x[:4]): x[7] for x in X}; g = lambda a, b: 100 * (T[a] / T[b] - 1); m = lambda v: sum(v) / len(v)
    for w in ("long", "chat"):
        for o in O[1:3]:
            for s in S:
                v = [g((w, d, "as sent", s), (w, d, o, s)) for d in range(3)]; print(w, s, o, "over as sent", f"{m(v):+.1f}%", [round(x, 1) for x in v])
        for s in S[1:]:
            v = [g((w, d, o, "default"), (w, d, o, s)) for d in range(3) for o in O[3:]]; print(w, s, "over the default in 30 shuffles:", f"mean {m(v):+.1f}%, {min(v):+.1f} to {max(v):+.1f}, faster in {sum(x > 0 for x in v)}")
            print("   the same shuffles under", s, "differ by", [f"{100 * (max(z) / min(z) - 1):.0f}%" for z in ([T[w, d, o, s] for o in O[3:]] for d in range(3))])
