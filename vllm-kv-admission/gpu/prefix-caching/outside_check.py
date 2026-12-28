"""usage (in vllm-kv-admission): python gpu/prefix-caching/outside_check.py VLLM_SRC OUT.json"""
import json, math, os, random, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
A.BLOCK = 256
create, Request = A.create_scheduler, A.Request
A.create_scheduler = lambda **k: create(**{**k, "max_num_seqs": 512, "max_num_batched_tokens": 2048})
# prompts of one group of 16 are the same
A.Request = lambda rid, tokens, *x, **k: Request(rid, [100 + int(rid) // 16] * len(tokens), *x, **k)


def job(a):
    pc, sigma, s, seed = a
    rng = random.Random(f"titan-{sigma}-{seed}")
    o = [min(max(round(rng.lognormvariate(math.log(768), sigma)), 1), 3072) for _ in range(768)]
    r = A.simulate(s, [(0, 300, x, x) for x in o], blocks=992, max_len=4096, prefix_caching=pc)
    return dict(caching=pc, sigma=sigma, setting=s, seed=seed, stops=r["preemptions"], steps=r["steps"], scheduled=r["scheduled"], generated=sum(o), max_running=r["max_running"])


if __name__ == "__main__":
    with Pool(5) as p:
        rows = p.map(job, [(c, g, s, d) for c in (True, False) for g in (0.6, 0.8, 1.0) for s in ("default", "wm0.03", "wm0.1") for d in range(2)], chunksize=1)
    json.dump(rows, open(OUT, "w"), indent=0)
    print("| Caching | Spread | Setting | Stops, each run | Steps | Tokens computed / generated |\n|---|---|---|---|---|---|")
    for i in range(0, len(rows), 2):
        a, b = rows[i:i + 2]
        print(f"| {'on' if a['caching'] else 'off'} | {a['sigma']} | {a['setting']} | {a['stops']}, {b['stops']} | {a['steps']}, {b['steps']} | {a['scheduled'] / a['generated']:.3f}, {b['scheduled'] / b['generated']:.3f} |")
