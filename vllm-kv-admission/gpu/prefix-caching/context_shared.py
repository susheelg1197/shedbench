"""Shared prompts (stairs_shared.py) with a cost for cached context. usage (in vllm-kv-admission; needs numpy): python gpu/prefix-caching/context_shared.py work/src"""
import json, os, statistics as st, sys
from multiprocessing import Pool
sys.path[:0] = [os.getcwd(), os.path.dirname(os.path.abspath(__file__))]
if __name__ == "__main__": os.environ["XK"] = sys.argv[1]
sys.argv = ["x", os.environ["XK"]]
import context_clock as C  # noqa: E402

if __name__ == "__main__":
    D = [0, 1, 2, *range(100, 112)]; S = ("default", "wm0.02", "wm0.05")
    with Pool(4) as p: T = dict(p.map(C.job, C.TIMED + [(True, w, s, d, n) for w in C.REC for n in (256, 512) for s in S for d in D], chunksize=1))
    out = {}
    for w in C.REC:
        for f in C.FORMS:
            _, sec = C.clock(T, w, f)
            for n in (256, 512):
                for s in S[1:]:
                    g = [100 * (sec(T[True, w, "default", d, n]) / sec(T[True, w, s, d, n]) - 1) for d in D]; out[f"{w}|{f}|{n}|{s}"] = g
                    print(f"{w:5} {n} shared, {s[2:]}, {f:16} {st.mean(g):+.1f} ({min(g):+.1f} to {max(g):+.1f})")
    json.dump(out, open("gpu/prefix-caching/context_shared.json", "w"), indent=0)
