"""Replay for the test of request limits against the watermark (LIMITS-PLAN.md): caching on, blocks of 32 tokens.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/cpu-timing/expect_limits.py work/src gpu/cpu-timing/cases.json OUT.json
Tries every request limit from 10 to 60, picks one per workload by modelled time over all sets, and writes the cases and the expected counts."""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":
    os.environ["XL"] = json.dumps(sys.argv[1:4])
SRC, F, OUT = json.loads(os.environ["XL"])
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
CLOCK = dict(chat=(26.8, 2.54, 1.27), long=(27.9, 2.34, 1.19), equal=(27.9, 2.34, 1.19))   # ms: STEADY-PREDICTED.md; equal borrows long's
LIMITS = [f"seqs{n}" for n in range(10, 61)]


def job(a):
    case, reqs, s = a
    A.BLOCK = 32
    r = A.simulate(s, [(0, p, o, o) for p, o in reqs], blocks=1024, max_len=4096, prefix_caching=True)
    return case, s, [r["preemptions"], r["steps"], r["scheduled"]], r["max_running"]


if __name__ == "__main__":
    C = {k: dict(requests=v["requests"]) for k, v in json.load(open(F)).items()}
    C["equal-0"] = dict(requests=[[400, 1000]] * 120)
    E = {}
    with Pool(5) as p:
        for c, s, r, m in p.imap_unordered(job, [(c, v["requests"], s) for c, v in C.items() for s in ("default", "wm0.02", "wm0.05", *LIMITS)], chunksize=1):
            E[c, s] = r, m

    def sec(c, s):
        k = CLOCK[c.split("-")[0]]; out = sum(o for _, o in C[c]["requests"]); e = E[c, s][0]
        return (k[0] * e[1] + k[1] * out + k[2] * (e[2] - out)) / 1000
    gain = lambda c, s: 100 * (sec(c, "default") / sec(c, s) - 1)
    best = {}
    for w in CLOCK:
        cs = [c for c in C if c.startswith(w)]; m = {s: sum(gain(c, s) for c in cs) / len(cs) for s in LIMITS}
        best[w] = max(m, key=m.get); print(w, "best", best[w], "| gain of each limit", {s[4:]: round(v, 1) for s, v in m.items()})
    for c in C:
        # equal answers: 23 is the number of requests that fit with their full length (1,023 usable blocks, 44 each)
        use = ["default", "wm0.05", *(["seqs25", "seqs23"] if c.startswith("equal") else ["seqs26", "seqs32"])]
        assert all(b in ("seqs26", "seqs32", "seqs25") for b in best.values())
        C[c]["expected"] = {f"{s}|on": E[c, s][0] for s in use}
        print(c, {s: (E[c, s][0], "running", E[c, s][1], f"{sec(c, s):.0f} s", f"{gain(c, s):+.1f}%") for s in use})
    json.dump(C, open(OUT, "w"))
