"""Replay for the test of a small default watermark (DEFAULT-PLAN.md): caching on, blocks of 32 tokens. Writes cases_default.json and prints modelled gains.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/cpu-timing/expect_default.py work/src CASES.json WINDOWS_CODE_512.json OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":      # spawned workers see the shortened argv, so the settings travel in the environment
    os.environ["XD"] = json.dumps(sys.argv[1:5])
SRC, F, W, OUT = json.loads(os.environ["XD"])
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
S = ("default", "wm0.02", "wm0.05")
CLOCK = dict(chat=(26.8, 2.54, 1.27), long=(27.9, 2.34, 1.19), code=(26.8, 2.54, 1.27))   # ms: STEADY-PREDICTED.md; code borrows chat's


def job(a):
    case, reqs, s = a
    A.BLOCK = 32
    r = A.simulate(s, [(0, p, o, o) for p, o in reqs], blocks=1024, max_len=4096, prefix_caching=True)
    return case, s, [r["preemptions"], r["steps"], r["scheduled"]], r["max_running"]


if __name__ == "__main__":
    C = {k: dict(requests=v["requests"]) for k, v in json.load(open(F)).items()}
    C.update({f"code-{k}": dict(requests=v) for k, v in json.load(open(W)).items()})
    with Pool(5) as p:
        for c, s, r, m in p.map(job, [(c, v["requests"], s) for c, v in C.items() for s in S], chunksize=1):
            C[c].setdefault("expected", {})[f"{s}|on"] = r; C[c].setdefault("max_running", {})[s] = m
    for c, v in C.items():
        k = CLOCK[c.split("-")[0]]; out = sum(o for _, o in v["requests"])
        T = {s: (k[0] * e[1] + k[1] * out + k[2] * (e[2] - out)) / 1000 for s in S for e in [v["expected"][f"{s}|on"]]}
        print(c, len(v["requests"]), "requests", v["expected"], "running", v["max_running"], "seconds", {s: round(t) for s, t in T.items()}, "gain", {s: f"{100 * (T['default'] / T[s] - 1):+.1f}%" for s in S[1:]})
    json.dump(C, open(OUT, "w"))
