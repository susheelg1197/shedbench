"""The timed bursts with prefix caching off and on, with a clock read off the T4's recorded steps instead of a straight line. See STAIRS.md.
usage (in vllm-kv-admission): python gpu/prefix-caching/stairs_gpu.py VLLM_SRC stairs_fit.json OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":
    os.environ["XG"] = json.dumps(sys.argv[1:4])
SRC, FITS, OUT = json.loads(os.environ["XG"]); C = json.load(open(FITS))
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A


def step_s(w, n, m):
    F, G = C[w]
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


def job(a):
    pc, w, s, d = a[:4]; fit = a[4] if len(a) > 4 else w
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
    S = ("default", "wm0.02", "wm0.05", "full")
    with Pool(5) as p: rows = p.map(job, [(c, w, s, d) for c in (False, True) for w in ("long", "chat") for s in S for d in range(3)], chunksize=1)
    json.dump(rows, open(OUT, "w")); T = {tuple(r[:4]): r for r in rows}
    for c in (False, True):
        for w in ("long", "chat"):
            print("on " if c else "off", w, "default seconds", [round(T[c, w, "default", d][7], 1) for d in range(3)], "steps", [T[c, w, "default", d][5] for d in range(3)])
            for s in S[1:]:
                g = [100 * (T[c, w, "default", d][7] / T[c, w, s, d][7] - 1) for d in range(3)]; print("   ", s, f"{sum(g) / 3:+.1f}", [round(x, 1) for x in g])
    if len(sys.argv) and os.environ.get("FRESH"):      # 12 request sets no GPU run used; each clock on each workload
        F = [(True, w, s, d, f) for w in ("long", "chat") for f in C for s in S for d in range(100, 112)]
        with Pool(5) as p: T = {a: r[7] for a, r in zip(F, p.map(job, F, chunksize=2))}
        json.dump([[*a, x] for a, x in T.items()], open(os.environ["FRESH"], "w"))
        for w in ("long", "chat"):
            for f in C:
                for s in S[1:]:
                    g = [100 * (T[True, w, "default", d, f] / T[True, w, s, d, f] - 1) for d in range(100, 112)]; print("fresh, on", w, "clock of", f, s, f"{sum(g) / 12:+.1f}, {min(g):+.1f} to {max(g):+.1f}")
