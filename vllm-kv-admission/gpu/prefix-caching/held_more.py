"""Shared prompts and other cache sizes, prefix caching on, priced with held_clock.py. Bursts of 128 requests.
usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/prefix-caching/held_more.py work/src"""
import json, os, statistics as st, sys
from multiprocessing import Pool
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.getcwd()]
import held_clock as H  # noqa: E402
C, A = H.C, H.A; REQ = A.Request; SIM = A.simulate


def job(a):
    pc, w, s, d, share, blocks = a
    A.Request = lambda rid, tokens, *x, **k: REQ(rid, [5] * min(share, max(len(tokens) - 16, 0)) + tokens[min(share, max(len(tokens) - 16, 0)):], *x, **k)
    A.simulate = lambda *x, **k: SIM(*x, **{**k, "blocks": blocks})
    try: return a, H.job((pc, w, s, d))[1]
    finally: A.Request, A.simulate = REQ, SIM


if __name__ == "__main__":
    D = [0, 1, 2, *range(100, 112)]; S = ("default", "wm0.02", "wm0.05"); CELLS = [(0, 2048), (256, 2048), (512, 2048), (0, 1024), (0, 1536), (0, 3072), (0, 4096)]
    with Pool(6) as p:
        T = dict(p.map(H.job, C.TIMED, chunksize=1)); M = dict(p.map(job, [(True, w, s, d, sh, b) for w in H.REC for sh, b in CELLS for s in S for d in D], chunksize=1))
    out = {}
    print("| Workload | Shared tokens | Cache, tokens | Form | 2% | 5% |\n|---|---|---|---|---|---|")
    for w in H.REC:
        CL = {f: H.clock(T, w, f)[1] for f in C.FORMS}
        for sh, b in CELLS:
            for f, sec in CL.items():
                base = [sec(M[True, w, "default", d, sh, b]) for d in D]; o = []
                for s in S[1:]:
                    g = [100 * (x / sec(M[True, w, s, d, sh, b]) - 1) for x, d in zip(base, D)]; out[f"{w}|{sh}|{b}|{f}|{s}"] = g; o.append(f"{st.mean(g):+.1f}% ({min(g):+.1f} to {max(g):+.1f})")
                print(f"| {w} | {sh} | {16 * b:,} | {f} | {' | '.join(o)} |")
    json.dump(out, open("gpu/prefix-caching/held_more.json", "w"), indent=0)
