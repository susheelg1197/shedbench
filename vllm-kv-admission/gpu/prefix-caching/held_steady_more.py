"""held_steady.py on 12 other request sets per workload, prefix caching on. usage (in vllm-kv-admission; needs numpy): python gpu/prefix-caching/held_steady_more.py work/src conv.csv
Chat: 12 windows of 640 requests from the Azure trace (../around-capacity names its source) that overlap neither each other nor the timed ones."""
import csv, json, multiprocessing as mp, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
if __name__ == "__main__": os.environ["XK"], TRACE = map(os.path.abspath, sys.argv[1:3])
import held_steady as Q  # noqa: E402
C, H = Q.C, Q.H; D = range(100, 112)
AT = (0, 1350, 2700, 4050, 6057, 6830, 7600, 8370, 10021, 11400, 12800, 14200); CHAT = {}


def run(a):
    import steady as S
    f = S.arrivals; S.arrivals = lambda w, load, d, conv, *x: f(w, load, d, CHAT, *x)
    try: return Q.run(a)
    finally: S.arrivals = f


if __name__ == "__main__":
    F = [x for x in ((int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(TRACE))) if x[1] > 0 and x[0] <= 3000]
    CHAT.update({str(d): F[a:a + 640] for d, a in zip(D, AT)})
    with mp.Pool(4) as p: T = dict(p.map(H.job, C.TIMED, chunksize=1))
    for w in C.REC:
        for f in C.FORMS: Q.SEC[w, f] = H.clock(T, w, f)[1]
    J = [(w, f, True, s, d) for w in C.REC for f in C.FORMS for s in ("default", "wm0.02", "wm0.05", "full") for d in D]
    with mp.get_context("fork").Pool(6) as p: out = p.map(run, J, chunksize=1)
    json.dump(out, open(os.path.join(HERE, "held_steady_more.json"), "w"), indent=0, default=float); G = {(r["work"], r["form"], r["setting"], r["seed"]): r for r in out}
    print("| Workload | Form | Setting | Tokens/s against the default (95% interval) | Sets slower | Mean first token, change (95% interval) |\n|---|---|---|---|---|---|")
    for w in C.REC:
        for s in ("wm0.02", "wm0.05", "full"):
            for f in C.FORMS:
                g = [100 * (G[w, f, s, d]["tok_per_s"] / G[w, f, "default", d]["tok_per_s"] - 1) for d in D]; t = [G[w, f, s, d]["ttft_mean"] - G[w, f, "default", d]["ttft_mean"] for d in D]
                ci = lambda v: f"{st.mean(v):+.1f}{{}} ({st.mean(v) - 2.201 * st.stdev(v) / 12 ** .5:+.1f} to {st.mean(v) + 2.201 * st.stdev(v) / 12 ** .5:+.1f})"
                print(f"| {w} | {f} | {s} | {ci(g).format('%')} | {sum(x < 0 for x in g)} of 12 | {ci(t).format(' s')} |")
