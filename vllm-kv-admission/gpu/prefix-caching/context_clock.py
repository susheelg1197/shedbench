"""The gains with caching on again, priced with a cost for cached context (STAIRS.md, "A cost we had left out").
usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/prefix-caching/context_clock.py work/src
1. Replays the timed caching-off bursts through vLLM's scheduler and joins each step's pieces (new tokens, cached tokens before them) to the
   T4's recorded step times. 2. Fits F(running requests) + cost of the pieces, three forms. 3. Prices the replays with caching on."""
import collections, gzip, json, os, statistics as st, sys
from multiprocessing import Pool
sys.path[:0] = [os.getcwd()]
if __name__ == "__main__": os.environ["XK"] = sys.argv[1]
sys.argv = ["x", os.environ["XK"], "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A; REQ = A.Request; REC = {"long": "gpu/steps", "chat": "gpu/trace/steps"}; KN = (0, 384, 768, 1536)


def job(a):
    pc, w, s, d, share = (*a, 0)[:5]; log, old = [], A.build               # share: the first tokens of every prompt are the same
    A.Request = lambda rid, tokens, *x, **k: REQ(rid, [5] * min(share, max(len(tokens) - 16, 0)) + tokens[min(share, max(len(tokens) - 16, 0)):], *x, **k)
    q = R.requests(w, d, 128) if d < 100 or w == "long" else [tuple(x) for x in json.load(open("gpu/around-capacity/timed/chat_sets.json"))[str(d)][:128]]

    def build(*x):
        z = old(*x); f = z.schedule

        def schedule(*y, **k):
            o = f(*y, **k); v = o.num_scheduled_tokens
            log.append((sum(n == 1 for n in v.values()), [(n, z.requests[r].num_computed_tokens - n) for r, n in v.items() if n > 1])); return o
        z.schedule = schedule; return z
    A.build = build
    try: A.simulate(s, [(0, p, o, o) for p, o in q], blocks=2048, max_len=4096, prefix_caching=pc)
    finally: A.build = old
    return a, log


def feats(form, n, p):
    m = sum(v for v, _ in p); big = n + m > 128                          # above 128 tokens the engine runs without a compiled graph
    if form == "attention":  x = [m, sum(v * v / 2 + v * c for v, c in p) / 1e3]                       # new tokens times all tokens they look at
    elif form == "attention, free": x = [m, sum(v * v / 2 for v, _ in p) / 1e3, sum(v * c for v, c in p) / 1e3]
    else: x = [sum((max(c + v - k, 0) ** e - max(c - k, 0) ** e) / 1e3 ** (e - 1) for v, c in p) for k in KN for e in [1 if k == 0 else 2]]
    return x + [len(p), 1.0 * big, n * big]


def clock(T, w, form):
    """Seconds of a run (its step log), from the recorded caching-off steps of workload w. T holds their replays, see job()."""
    import numpy as np
    pure, M = collections.defaultdict(list), []
    for s in ("default", "wm0.05", "full"):
        for sl in ("1x", "4x")[:1 if s == "full" else 2]:                # full with a loose limit is another schedule
            for d in range(3):
                L = json.load(gzip.open(f"{REC[w]}/main-sync-{s}-{sl}-s{d}-n128.json.gz", "rt")); g = T[False, w, s, d]
                assert len(L) == len(g) and all(a[1] == b[0] and a[2] == sum(v for v, _ in b[1]) for a, b in zip(L, g)), "the replay is not the recorded run"
                for (n, p), a, b in zip(g, L, L[1:]): M.append((n, p, b[0] - a[0])) if p else pure[n].append(b[0] - a[0])
    f = {n: st.mean(v) for n, v in pure.items() if len(v) >= 20}; ks = sorted(f); F = np.interp(range(300), ks, [f[k] for k in ks])
    X = np.array([feats(form, n, p) for n, p, _ in M]); y = np.array([t - F[n] for n, _, t in M]); W = 1 / np.sqrt([t for *_, t in M]); co = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)[0]
    return M, lambda log: sum(F[n] + (float(np.dot(feats(form, n, p), co)) if p else 0) for n, p in log)


FORMS = ("attention", "attention, free", "bends")
TIMED = [(False, w, s, d) for w in REC for s in ("default", "wm0.05", "full") for d in range(3)]

if __name__ == "__main__":
    J = [(c, w, s, d) for c in (False, True) for w in REC for s in ("default", "wm0.02", "wm0.05", "full") for d in range(3)] + [(True, w, s, d) for w in REC for s in ("default", "wm0.02", "wm0.05") for d in range(100, 112)]
    with Pool(4) as p: T = dict(p.map(job, J, chunksize=1))
    out = {}
    for w in REC:
        for form in FORMS:
            M, sec = clock(T, w, form); hit = [x for x in M if any(c for _, c in x[1])]
            if form == FORMS[0]: print(f"\n{w}: {len(M)} recorded steps with prompt work, {len(hit)} of them on top of cached context")
            for c, S in ((False, range(3)), (True, range(3)), (True, range(100, 112))):
                b = {d: sec(T[c, w, "default", d]) for d in S}; o = []
                for s in ("wm0.02", "wm0.05") + (("full",) if len(b) == 3 else ()):          # full: reservation with the exact limit
                    g = [100 * (b[d] / sec(T[c, w, s, d]) - 1) for d in S]; out[f"{w}|{form}|{'on' if c else 'off'}|{len(g)}|{s}"] = g; o.append(f"{s}: {st.mean(g):+.1f} ({min(g):+.1f} to {max(g):+.1f})")
                print(f"  {form:16} caching {'on ' if c else 'off'} {len(b):2} sets", "  ".join(o))
        for n, p, t in [x for x in hit if sum(v for v, _ in x[1]) < 400]: print("  small step on cached context:", n, "running, (new, cached)", p, f"recorded {1e3 * t:.0f} ms, by bends {1e3 * sec([(n, p)]):.0f} ms")
    json.dump(out, open("gpu/prefix-caching/context_clock.json", "w"), indent=0)
