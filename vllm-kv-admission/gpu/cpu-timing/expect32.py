"""Replay the burst cases with cache blocks of 32 tokens (vLLM's CPU backend needs a multiple of 32). Same cache: 1,024 x 32 = 2,048 x 16 tokens.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/cpu-timing/expect32.py work/src PATH/cases.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
SRC, F = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A


def job(a):
    case, reqs, setting, on, block = a
    A.BLOCK = block
    r = A.simulate(setting, [(0, p, o, o) for p, o in reqs], blocks=32768 // block, max_len=4096, prefix_caching=on)
    return case, f"{setting}|{'on' if on else 'off'}", block, [r["preemptions"], r["steps"], r["scheduled"]]


if __name__ == "__main__":
    C = json.load(open(F))
    jobs = [(c, v["requests"], s, on, b) for c, v in C.items() for s in ("default", "wm0.05") for on in (False, True) for b in (16, 32)]
    with Pool(5) as p:
        out = p.map(job, jobs, chunksize=1)
    for c, k, b, r in out:
        if b == 16:
            old = C[c].get("expected16", C[c]["expected"])[k]
            assert old == r, ("replay changed", c, k, old, r)
    for c in C:
        C[c].setdefault("expected16", C[c]["expected"])
        C[c]["expected"] = {k: r for cc, k, b, r in out if cc == c and b == 32}
        print(c, "16:", C[c]["expected16"], "32:", C[c]["expected"])
    json.dump(C, open(F, "w"))
