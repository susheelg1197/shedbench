"""usage (in vllm-kv-admission): python gpu/prefix-caching/pool_sizes.py VLLM_SRC OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
FIT = {"long": (15.78, 1.021, 0.156), "chat": (15.38, 1.205, 0.287)}
POOLS, S = (1024, 2048, 4096), ("default", "wm0.02", "wm0.05")


def job(a):
    pc, w, blocks, s, d = a
    q = R.requests(w, d, 256)
    r = R.A.simulate(s, [(0, p, o, o) for p, o in q], blocks=blocks, max_len=4096, prefix_caching=pc)
    out, f = sum(o for _, o in q), FIT[w]
    return dict(caching=pc, work=w, blocks=blocks, setting=s, seed=d, requests=len(q), stops=r["preemptions"], repeated_pct=r["recomputed_pct"],
                steps=r["steps"], seconds=(f[0] * r["steps"] + f[1] * out + f[2] * (r["scheduled"] - out)) / 1000)


if __name__ == "__main__":
    with Pool(5) as p:
        rows = p.map(job, [(c, w, b, s, d) for c in (False, True) for w in FIT for b in POOLS for s in S for d in range(3)], chunksize=1)
    json.dump(rows, open(OUT, "w"), indent=0)
    G = {(r["caching"], r["work"], r["blocks"], r["setting"], r["seed"]): r for r in rows}
    print("| Workload | Pool, tokens | Caching | Default repeats | Watermark 2% | Watermark 5% |\n|---|---|---|---|---|---|")
    for w in FIT:
        for b in POOLS:
            for c in (False, True):
                g = [[100 * (G[c, w, b, "default", d]["seconds"] / G[c, w, b, s, d]["seconds"] - 1) for d in range(3)] for s in S[1:]]
                rep = sum(G[c, w, b, "default", d]["repeated_pct"] for d in range(3)) / 3
                print(f"| {w} | {b * 16:,} | {'on' if c else 'off'} | {rep:.1f}% | " + " | ".join(f"{sum(x) / 3:+.1f}% ({', '.join(f'{y:+.1f}' for y in x)})" for x in g) + " |")
