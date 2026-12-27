"""CPU counts for the third GPU round. usage: round3_expect.py SRC OUTDIR"""
import json, math, random, sys
from multiprocessing import Pool
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], "round3", SRC, OUT]
import admission as A  # noqa: E402
CONV = json.load(open("conv_windows.json"))
_build = A.build


def build(rule, *a):
    if not rule.startswith("seqs"):
        return _build(rule, *a)
    s = _build("default", *a)
    s.max_num_running_reqs = s.max_num_active_reqs = s.scheduler_config.max_num_seqs = int(rule[4:])  # what max_num_seqs sets
    return s


A.build = build


def requests(work, seed, n):
    """(prompt, output) pairs; the same code is in bench.py."""
    if work == "chat":
        return [tuple(x) for x in CONV[str(seed)][:n]]
    if work == "equal":
        return [(400, 1000)] * n
    rng = random.Random(f"{'heavy' if work == 'long' else 'short'}-burst-{seed}")
    p = [rng.randint(410, 614) for _ in range(n)]
    if work == "short":
        return list(zip(p, [rng.randint(64, 192) for _ in range(n)]))
    return list(zip(p, [min(max(round(rng.lognormvariate(math.log(512) - 0.5, 1)), 1), 2048) for _ in range(n)]))


CELLS = {"default": ["short", "long", "chat", "equal"], "wm0.02": ["short", "long", "chat"], "wm0.05": ["short", "long", "chat", "equal"],
         "seqs24": ["short", "long", "chat"], "full": ["equal"]}
N = {"short": 128, "long": 128, "chat": 128, "equal": 64}


def job(a):
    setting, work, seed = a
    q = requests(work, seed, N[work]); r = A.simulate(setting, [(0, p, o, o) for p, o in q], blocks=2048, max_len=4096)
    return f"{setting}|{work}|{seed}", dict(preemptions=r["preemptions"], steps=r["steps"], scheduled_tokens=r["scheduled"], out=sum(o for _, o in q), max_running=r["max_running"])


if __name__ == "__main__":
    with Pool(5) as p:
        E = dict(p.map(job, [(s, w, d) for s, ws in CELLS.items() for w in ws for d in (0, 1, 2)], chunksize=1))
    json.dump(E, open(OUT + "/expect_round3.json", "w"))
    F = {"long fit": (15.78, 1.021, 0.156), "chat fit": (15.38, 1.205, 0.287), "both": (17.76, 0.583, 0.415)}
    t = lambda e, f: (f[0] * e["steps"] + f[1] * e["out"] + f[2] * (e["scheduled_tokens"] - e["out"])) / 1000
    for w in N:
        print("\n" + w, "| preemptions", {s: [E[f"{s}|{w}|{d}"]["preemptions"] for d in (0, 1, 2)] for s in CELLS if w in CELLS[s]}, "| running", {s: E[f"{s}|{w}|0"]["max_running"] for s in CELLS if w in CELLS[s]})
        for n, f in F.items():
            print("  ", n, {s: [round(100 * (t(E[f"default|{w}|{d}"], f) / t(E[f"{s}|{w}|{d}"], f) - 1), 1) for d in (0, 1, 2)] for s in CELLS if w in CELLS[s] and s != "default"}, "default s", round(t(E[f"default|{w}|0"], f)))
    print("total s", {n: round(sum(t(e, f) for e in E.values())) for n, f in F.items()})
