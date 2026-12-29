"""Fits the prompt part of the clock in try_your_load.py, with the cost of cached context, on the T4's recorded chat and long bursts.
usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/prefix-caching/tool_clock.py work/src   -> t4_steps.json, key "prompt_cost" """
import gzip, json, os, sys
from multiprocessing import Pool
sys.path[:0] = [os.getcwd(), os.path.dirname(os.path.abspath(__file__))]
if __name__ == "__main__": os.environ["XK"] = sys.argv[1]
sys.argv = ["x", os.environ["XK"]]
import context_clock as C  # noqa: E402

if __name__ == "__main__":
    import numpy as np
    J = json.load(open("t4_steps.json")); F = J["running"]; X, y, W = [], [], []
    with Pool(4) as p: T = dict(p.map(C.job, [(False, w, s, d) for w in C.REC for s in ("default", "wm0.05", "full") for d in range(3)]))
    for (_, w, s, d), g in T.items():
        for sl in ("1x", "4x")[:1 if s == "full" else 2]:
            L = json.load(gzip.open(f"{C.REC[w]}/main-sync-{s}-{sl}-s{d}-n128.json.gz", "rt")); assert len(L) == len(g)
            for (n, p), a, b in zip(g, L, L[1:]):
                if p: t = 1e3 * (b[0] - a[0]); X.append(C.feats("attention", n, p)); y.append(t - F[n]); W.append(t ** -.5)
    X, y, W = map(np.array, (X, y, W)); co = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)[0]
    J["prompt_cost"] = [round(float(c), 5) for c in co]
    J["what"] = "Tesla T4, 1.5B model: ms of a step by number of running requests (index), and extra ms for prompt work: per new token, per 1,000 pairs of a new token and a token it looks at, per request with prompt work, for a step above 128 tokens, and per running request in such a step. From recorded steps, see gpu/prefix-caching/tool_clock.py"
    J.pop("prompt", None); json.dump(J, open("t4_steps.json", "w")); print(len(y), "steps", J["prompt_cost"], "rms", round(float(np.sqrt(((y - X @ co) ** 2).mean())), 1), "ms; mean step", round(float(y.mean())), "ms")
