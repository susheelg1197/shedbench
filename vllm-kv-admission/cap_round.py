"""Tuned request limit against a watermark (PREDICTIONS-CAP.md). usage: cap_round.py SRC OUT.json"""
import json, sys
from multiprocessing import Pool

if sys.argv[1] != "cap":  # admission.py reads the source path from argv[2]; workers inherit this argv
    sys.argv = [sys.argv[0], "cap", sys.argv[1], sys.argv[2]]
import admission as A  # noqa: E402
import trace_round as T  # noqa: E402

LIMITS = [8, 12, 16, 24, 32, 48, 64, 96]
_build = A.build


def build(rule, *a):
    if not rule.startswith("max"):
        return _build(rule, *a)
    s = _build("default", *a)
    s.max_num_active_reqs = int(rule[3:])  # what max_num_active_seqs sets
    return s


A.build = build


def workload(name, seed):
    if name in ("conv", "code"):
        return T.workload(name, "burst", "exact", seed)
    if name == "equal":
        return [(0, 400, 1000, 1000)] * 512
    return A.workload(name, "burst", "1x", seed)


def job(a):
    name, rule, seed = a
    return dict(workload=name, rule=rule, seed=seed, **A.simulate(rule, workload(name, seed)))


if __name__ == "__main__":
    rules = ["default", "wm0.02", "wm0.05"] + [f"max{n}" for n in LIMITS]
    jobs = [("conv", r, s) for r in rules for s in range(10)]
    jobs += [(n, r, s) for n in ("code", "heavy", "short") for r in rules for s in range(5)] + [("equal", r, 0) for r in rules]
    with Pool(5) as p:
        out = p.map(job, jobs, chunksize=1)
    json.dump(out, open(sys.argv[3], "w")); print(len(out), "runs")
