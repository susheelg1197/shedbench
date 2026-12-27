"""CPU counts for the GPU run on Azure conversation windows. usage: gpu_trace_expect.py SRC OUTDIR"""
import json, random, sys
from multiprocessing import Pool

if sys.argv[1] != "gputrace":
    sys.argv = [sys.argv[0], "gputrace", sys.argv[1], sys.argv[2]]
import trace_round as T  # noqa: E402
A = T.A
CAP, MAXP = 1000, 3000


def windows():
    R = [(p, o) for _, p, o in T.rows("conv")]
    out = {}
    for seed in (0, 1, 2, 99):
        i = random.Random(f"conv-{seed}").randrange(len(R) - 512)
        out[seed] = [r for r in R[i:i + 512] if r[0] <= MAXP][:256]
    return out


W = windows()


def job(a):
    n, setting, slack, seed = a
    reqs = [(0, p, o, o if slack == "1x" else CAP) for p, o in W[seed][:n]]
    r = A.simulate({"default": "default", "wm0.05": "wm0.05", "full": "full"}[setting], reqs, blocks=2048, max_len=4096)
    return f"{n}|sync|{setting}|{slack}|{seed}", dict(preemptions=r["preemptions"], steps=r["steps"], scheduled_tokens=r["scheduled"], out=sum(x[2] for x in reqs))


if __name__ == "__main__":
    jobs = [(n, s, k, d) for n in (256, 192, 128) for s in ("default", "wm0.05", "full") for k in ("1x", "4x") for d in (0, 1, 2)] + [(96, "default", "4x", 99)]
    with Pool(5) as p:
        E = dict(p.map(job, jobs, chunksize=1))
    json.dump(E, open(sys.argv[3] + "/expect_conv.json", "w")); json.dump(W, open(sys.argv[3] + "/conv_windows.json", "w"))
    a, b, c = 22.8, 0.531, 0.201  # ms, fitted in the first run's warm-up
    for n in (256, 192, 128):
        t = {k: sum((a * E[f"{n}|sync|{s}|{k2}|{d}"]["steps"] + b * E[f"{n}|sync|{s}|{k2}|{d}"]["out"] + c * (E[f"{n}|sync|{s}|{k2}|{d}"]["scheduled_tokens"] - E[f"{n}|sync|{s}|{k2}|{d}"]["out"])) for d in (0, 1, 2)) / 3000
             for k, s, k2 in (("default", "default", "1x"), ("wm", "wm0.05", "1x"), ("full1", "full", "1x"), ("full1000", "full", "4x"))}
        st = {k: sum(E[f"{n}|sync|{s}|{k2}|{d}"]["steps"] for d in (0, 1, 2)) for k, s, k2 in (("default", "default", "1x"), ("wm", "wm0.05", "1x"), ("full1", "full", "1x"), ("full1000", "full", "4x"))}
        print(n, "modelled s", {k: round(v) for k, v in t.items()}, "tok/s vs default", {k: round(100 * (t["default"] / v - 1), 1) for k, v in t.items()}, "per step", {k: round(100 * (st["default"] / v - 1), 1) for k, v in st.items()}, "preempt", [E[f"{n}|sync|default|1x|{d}"]["preemptions"] for d in (0, 1, 2)])
    print("warm", E["96|sync|default|4x|99"], {k: len(v) for k, v in W.items()})
