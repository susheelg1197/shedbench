"""context_clock.py with one more cost: at the same number of running requests a step gets slower with the tokens held in memory (held_context.py).
Everything is fitted on the T4's caching-off bursts. usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/prefix-caching/held_clock.py work/src"""
import collections, gzip, json, os, statistics as st, sys
from multiprocessing import Pool
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.getcwd()]
import context_clock as C  # noqa: E402
A = C.A; REC = C.REC


def job(a):
    pc, w, s, d = a; log, old = [], A.build
    q = C.R.requests(w, d, 128) if d < 100 or w == "long" else [tuple(x) for x in json.load(open("gpu/around-capacity/timed/chat_sets.json"))[str(d)][:128]]

    def build(*x):
        z = old(*x); f = z.schedule

        def schedule(*y, **k):
            o = f(*y, **k); v = o.num_scheduled_tokens; c = {r: z.requests[r].num_computed_tokens for r in v}
            log.append((sum(n == 1 for n in v.values()), [(n, c[r] - n) for r, n in v.items() if n > 1], sum(c[r] for r, n in v.items() if n == 1) / 1e3)); return o
        z.schedule = schedule; return z
    A.build = build
    try: A.simulate(s, [(0, p, o, o) for p, o in q], blocks=2048, max_len=4096, prefix_caching=pc)
    finally: A.build = old
    return a, log


def clock(T, w, form):
    import numpy as np
    pure, M = collections.defaultdict(list), []
    for s in ("default", "wm0.05", "full"):
        for sl in ("1x", "4x")[:1 if s == "full" else 2]:
            for d in range(3):
                L = json.load(gzip.open(f"{REC[w]}/main-sync-{s}-{sl}-s{d}-n128.json.gz", "rt")); g = T[False, w, s, d]; assert len(L) == len(g)
                for (n, p, h), a, b in zip(g, L, L[1:]): M.append((n, p, h, b[0] - a[0])) if p else pure[n].append((h, b[0] - a[0]))
    pure = {n: v for n, v in pure.items() if len(v) >= 20}; H = {n: st.mean(h for h, _ in v) for n, v in pure.items()}; F = {n: st.mean(t for _, t in v) for n, v in pure.items()}
    X = [(h - H[n], t - F[n]) for n, v in pure.items() for h, t in v if abs(t - F[n]) < .015]; k = sum(x * y for x, y in X) / sum(x * x for x, _ in X)
    ks = sorted(F); f = np.interp(range(300), ks, [F[n] for n in ks]); hm = np.interp(range(300), ks, [H[n] for n in ks]); base = lambda n, h: f[n] + k * (h - hm[n])
    X = np.array([C.feats(form, n, p) for n, p, *_ in M]); y = np.array([t - base(n, h) for n, _, h, t in M]); W = 1 / np.sqrt([m[3] for m in M]); co = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)[0]
    return k, lambda log: float(sum(base(n, h) + (np.dot(C.feats(form, n, p), co) if p else 0) for n, p, h in log))


if __name__ == "__main__":
    J = [(c, w, s, d) for c in (False, True) for w in REC for s in ("default", "wm0.02", "wm0.05", "full") for d in range(3)] + [(True, w, s, d) for w in REC for s in ("default", "wm0.02", "wm0.05") for d in range(100, 112)]
    with Pool(4) as p: T = dict(p.map(job, J, chunksize=1))
    out = {}
    print("| Workload | Caching | Sets | Form | 2% | 5% | Full, exact limit |\n|---|---|---|---|---|---|---|")
    for w in REC:
        for form in C.FORMS:
            k, sec = clock(T, w, form)
            for c, D in ((False, range(3)), (True, range(3)), (True, range(100, 112))):
                b = [sec(T[c, w, "default", d]) for d in D]; o = []
                for s in ("wm0.02", "wm0.05", "full"):
                    if (c, w, s, D[0]) not in T: o.append(""); continue
                    g = [100 * (x / sec(T[c, w, s, d]) - 1) for x, d in zip(b, D)]; out[f"{w}|{form}|{'on' if c else 'off'}|{len(g)}|{s}"] = g; o.append(f"{st.mean(g):+.1f}% ({min(g):+.1f} to {max(g):+.1f})")
                out[f"{w}|{form}|{'on' if c else 'off'}|{len(b)}|seconds"] = b
                print(f"| {w} | {'on' if c else 'off'} | {len(b)} | {form} | {' | '.join(o)} |")
            print(f"<!-- {w}, {form}: {1e3 * k:.2f} ms per 1,000 tokens held; default seconds, caching on: {', '.join(f'''{x:.1f}''' for x in out[f'{w}|{form}|on|3|seconds'])} -->")
    json.dump(out, open("gpu/prefix-caching/held_clock.json", "w"), indent=0)
