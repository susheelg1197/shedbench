"""usage (in vllm-kv-admission): python gpu/prefix-caching/shared_prompts.py VLLM_SRC OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
FIT = {"long": (15.78, 1.021, 0.206), "chat": (15.38, 1.205, 0.302)}
S = ("default", "wm0.02", "wm0.05", "full")
Request = R.A.Request


def job(a):
    w, share, s, d = a

    def shared(rid, tokens, *x, **k):
        n = min(share, max(len(tokens) - 16, 0))
        return Request(rid, [5] * n + tokens[n:], *x, **k)
    R.A.Request = shared
    q, f = R.requests(w, d, 128), FIT[w]
    r = R.A.simulate(s, [(0, p, o, o) for p, o in q], max_len=4096, prefix_caching=True)
    out = sum(o for _, o in q)
    return dict(work=w, shared=share, setting=s, seed=d, requests=len(q), stops=r["preemptions"], steps=r["steps"], scheduled=r["scheduled"],
                needed=sum(p + o - 1 for p, o in q), seconds=(f[0] * r["steps"] + f[1] * out + f[2] * (r["scheduled"] - out)) / 1000)


if __name__ == "__main__":
    with Pool(5) as p:
        rows = p.map(job, [(w, n, s, d) for w in FIT for n in (0, 256, 512) for s in S for d in range(3)], chunksize=1)
    json.dump(rows, open(OUT, "w"), indent=0)
    G = {(r["work"], r["shared"], r["setting"], r["seed"]): r for r in rows}
    print("| Workload | Shared tokens | Default stops | Default, tokens computed / needed | Watermark 2% | Watermark 5% | Full, exact limit |\n|---|---|---|---|---|---|---|")
    for w in FIT:
        for n in (0, 256, 512):
            b = [G[w, n, "default", d] for d in range(3)]
            g = [[100 * (b[d]["seconds"] / G[w, n, s, d]["seconds"] - 1) for d in range(3)] for s in S[1:]]
            print(f"| {w} | {n} | {sum(x['stops'] for x in b) / 3:.0f} | {sum(x['scheduled'] for x in b) / sum(x['needed'] for x in b):.2f} | "
                  + " | ".join(f"{sum(x) / 3:+.1f}% ({', '.join(f'{y:+.1f}' for y in x)})" for x in g) + " |")
