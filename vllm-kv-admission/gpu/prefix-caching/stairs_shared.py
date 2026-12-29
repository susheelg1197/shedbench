"""shared_prompts.py with a clock read off the T4's recorded steps instead of a straight line. See STAIRS.md.
usage (in vllm-kv-admission): python gpu/prefix-caching/stairs_shared.py VLLM_SRC stairs_fit.json OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":
    os.environ["XG"] = json.dumps(sys.argv[1:4])
SRC, FITS, OUT = json.loads(os.environ["XG"]); C = json.load(open(FITS))
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
REQ = A.Request


def step_s(w, n, m):
    F, G = C[w]
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


def job(a):
    pc, w, s, d, share = a; fit = w
    R.A.Request = lambda rid, tokens, *x, **k: REQ(rid, [5] * min(share, max(len(tokens) - 16, 0)) + tokens[min(share, max(len(tokens) - 16, 0)):], *x, **k)
    q = R.requests(w, d, 128) if d < 100 or w == "long" else [tuple(x) for x in json.load(open("gpu/around-capacity/timed/chat_sets.json"))[str(d)][:128]]
    log, old = [], A.build

    def build(*x):
        q = old(*x); f = q.schedule

        def schedule(*y, **z):
            o = f(*y, **z); v = list(o.num_scheduled_tokens.values()); n = sum(t == 1 for t in v); log.append((n, sum(v) - n)); return o
        q.schedule = schedule; return q
    A.build = build
    try: r = A.simulate(s, [(0, p, o, o) for p, o in q], blocks=2048, max_len=4096, prefix_caching=pc)
    finally: A.build = old
    return [pc, w, s, d, r["preemptions"], r["steps"], r["scheduled"], sum(step_s(fit, n, m) for n, m in log)]


if __name__ == "__main__":
    S, I = ("default", "wm0.02", "wm0.05"), [0, 1, 2, *range(100, 112)]
    F = [(True, w, s, d, n) for w in ("long", "chat") for n in (0, 256, 512) for s in S for d in I]
    with Pool(5) as p: T = {a: r for a, r in zip(F, p.map(job, F, chunksize=2))}
    json.dump([[*a, *r[4:]] for a, r in T.items()], open(OUT, "w"))
    for w in ("long", "chat"):
        for n in (0, 256, 512):
            print(w, n, "default stops", round(sum(T[True, w, "default", d, n][4] for d in I) / len(I)), *(f"{s} {sum(g) / len(g):+.1f} ({min(g):+.1f} to {max(g):+.1f})" for s in S[1:] for g in [[100 * (T[True, w, "default", d, n][7] / T[True, w, s, d, n][7] - 1) for d in I]]))
