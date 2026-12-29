"""A clock with the jumps that the timed runs show: on this CPU a step costs more each time the number of running requests passes a multiple of 8.
Fitted on the steps of LIMITS-PLAN.md's runs (Neoverse-N2), then checked against the measured gains, then used on request limits that were not timed.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/cpu-timing/stairs.py work/src ROWS.jsonl cases_limits.json CHAT_SETS.json OUT.json"""
import collections, json, os, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":
    os.environ["XS"] = json.dumps(sys.argv[1:6])
SRC, ROWS, CASES, CHAT, OUT = json.loads(os.environ["XS"])
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
LIMITS = [f"seqs{n}" for n in range(16, 61, 2)]
IDS = [str(n) for n in range(100, 112)]


def fit():
    """Median time of a step with n one-token parts and nothing else; then the cost of the other tokens from the steps that have some."""
    B, P = collections.defaultdict(list), []
    for l in open(ROWS):
        r = json.loads(l); L = r["step_log"]
        if r["machine"]["name"] != "Neoverse-N2": continue
        for a, b in zip(L, L[1:]):
            d = b[0] - a[0]
            (B[a[1]] if not a[2] else P).append(d if not a[2] else (a[1], a[2], d))
    f = {n: st.median(x) for n, x in B.items() if len(x) >= 30}; k = sorted(f)

    def one(n):
        if n in f: return f[n]
        if n < k[0]: return f[k[0]] * max(n, 1) / k[0]
        lo = max(x for x in k if x < n); hi = [x for x in k if x > n]
        return f[lo] + (f[hi[0]] - f[lo]) * (n - lo) / (hi[0] - lo) if hi else f[lo] + (n - lo) * 0.0012
    # rest = c0 + c1 * other tokens, least squares
    X = [p[1] for p in P]; Y = [p[2] - one(p[0]) for p in P]; mx, my = st.mean(X), st.mean(Y)
    c1 = sum((x - mx) * (y - my) for x, y in zip(X, Y)) / sum((x - mx) ** 2 for x in X)
    return [one(n) for n in range(0, 257)], my - c1 * mx, c1


def job(a):
    tag, reqs, s, (f, c0, c1) = a
    A.BLOCK = 32; log = []; old = A.build

    def build(*x):
        q = old(*x); sched = q.schedule

        def schedule(*y, **z):
            o = sched(*y, **z); v = list(o.num_scheduled_tokens.values()); n = sum(t == 1 for t in v); log.append((n, sum(v) - n)); return o
        q.schedule = schedule; return q
    A.build = build
    try: r = A.simulate(s, [(0, p, o, o) for p, o in reqs], blocks=1024, max_len=4096, prefix_caching=True)
    finally: A.build = old
    return tag, s, sum(f[n] + (c0 + c1 * m if m else 0) for n, m in log), r["preemptions"]


if __name__ == "__main__":
    C = fit(); print("other tokens: %.1f ms and %.3f ms each" % (C[1] * 1000, C[2] * 1000))
    D = {k: v["requests"] for k, v in json.load(open(CASES)).items()}; chat = json.load(open(CHAT))
    Q = {("timed", k): q for k, q in D.items()} | {("chat", i): [tuple(x) for x in chat[i][:128]] for i in IDS} | {("long", i): R.requests("long", int(i), 128) for i in IDS}
    T, N = {}, {}
    with Pool(5) as p:
        for t, s, x, n in p.imap_unordered(job, [(t, q, s, C) for t, q in Q.items() for s in ["default", "wm0.02", "wm0.05", *LIMITS, *(["seqs23", "seqs25"] if t[0] == "timed" else [])]], chunksize=2):
            T[t, s] = x; N[t, s] = n
    json.dump([[*t, s, x, N[t, s]] for (t, s), x in sorted(T.items())], open(OUT, "w"))
    g = lambda t, s: 100 * (T[t, "default"] / T[t, s] - 1)
    M = collections.defaultdict(list)
    for l in open(ROWS):
        r = json.loads(l); M[r["case"], r["rep"], r["setting"]] = r["seconds"]
    print("\ncheck against the measured gains, %: measured / this clock")
    for w in ("chat", "long", "equal"):
        cs = [c for c in D if c.startswith(w)]
        for s in sorted({k[2] for k in M if k[0] in cs} - {"default"}):
            m = st.mean(100 * (M[c, n, "default"] / M[c, n, s] - 1) for c in cs for n in "0123"); print(f"  {w} {s}: {m:+.1f} / {st.mean(g(('timed', c), s) for c in cs):+.1f}")
        print(f"  {w}, every limit:", {int(s[4:]): round(st.mean(g(("timed", c), s) for c in cs), 1) for s in LIMITS})
    say = lambda x: f"mean {st.mean(x):+.1f}, {min(x):+.1f} to {max(x):+.1f}"
    best = {t: max(LIMITS, key=lambda s: g(t, s)) for t in Q if t[0] != "timed"}
    print("\nfresh sets, limit tuned on one and used on another")
    for w in ("chat", "long"):
        I = [(w, i) for i in IDS]; print(f"{w}: best limits {[int(best[t][4:]) for t in I]}; 5%: {say([g(t, 'wm0.05') for t in I])}; own best limit: {say([g(t, best[t]) for t in I])}")
        for v in ("chat", "long"):
            d = [g(b, best[a]) - g(b, "wm0.05") for a in [(v, i) for i in IDS] for b in I if a != b]; print(f"  from {v}: points ahead of 5% {say(d)}; ahead in {sum(x > 0 for x in d)} of {len(d)}")
