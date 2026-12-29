"""pool_sizes.py with a clock read off the T4's recorded steps instead of a straight line. See STAIRS.md.
usage (in vllm-kv-admission): python gpu/prefix-caching/stairs_pools.py VLLM_SRC stairs_fit.json OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":
    os.environ["XG"] = json.dumps(sys.argv[1:4])
SRC, FITS, OUT = json.loads(os.environ["XG"]); C = json.load(open(FITS))
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A


SEEN = [0]


def step_s(w, n, m):
    F, G = C[w]; SEEN[0] = max(SEEN[0], n)
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


def job(a):
    pc, w, blocks, s, d = a; q, fit = R.requests(w, d, 256), w
    log, old = [], A.build

    def build(*x):
        q = old(*x); f = q.schedule

        def schedule(*y, **z):
            o = f(*y, **z); v = list(o.num_scheduled_tokens.values()); n = sum(t == 1 for t in v); log.append((n, sum(v) - n)); return o
        q.schedule = schedule; return q
    A.build = build
    try: r = A.simulate(s, [(0, p, o, o) for p, o in q], blocks=blocks, max_len=4096, prefix_caching=pc)
    finally: A.build = old
    return [pc, w, blocks, s, d, r["preemptions"], r["steps"], r["scheduled"], sum(step_s(fit, n, m) for n, m in log), sum(n > 62 for n, _ in log) / len(log)]


if __name__ == "__main__":
    S, P = ("default", "wm0.02", "wm0.05"), (1024, 2048, 4096)
    F = [(c, w, b, s, d) for c in (False, True) for w in ("long", "chat") for b in P for s in S for d in range(3)]
    with Pool(5) as p: T = dict(zip(F, p.map(job, F, chunksize=1)))
    json.dump(list(T.values()), open(OUT, "w"))
    print("| Workload | Pool, tokens | Caching | Watermark 2% | Watermark 5% | Steps beyond the recorded batch sizes |\n|---|---|---|---|---|---|")
    for w in ("long", "chat"):
        for b in P:
            for c in (False, True):
                g = [[100 * (T[c, w, b, "default", d][8] / T[c, w, b, s, d][8] - 1) for d in range(3)] for s in S[1:]]
                print(f"| {w} | {b * 16:,} | {'on' if c else 'off'} | " + " | ".join(f"{sum(x) / 3:+.1f}% ({', '.join(f'{y:+.1f}' for y in x)})" for x in g) + f" | {100 * sum(T[c, w, b, 'default', d][9] for d in range(3)) / 3:.0f}% |")
