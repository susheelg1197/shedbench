"""Second round (PREDICTIONS-2.md): other pool sizes (burst) and other loads (steady). usage: round2.py SRC OUT.json"""
import json, random, sys
from multiprocessing import Pool

if sys.argv[1] != "grid2":  # admission.py reads the source path from argv[2]; workers inherit this argv
    sys.argv = [sys.argv[0], "grid2", sys.argv[1], sys.argv[2]]
import admission as A  # noqa: E402

CELLS = [(b, 0.9, "burst") for b in (1024, 4096)] + [(2048, l, "steady") for l in (0.7, 1.1)]


def workload(kind, arrival, slack, seed, blocks, load):
    # A.workload with its fixed 0.9 load rescaled: arrival gaps shrink by load / 0.9. Same prompts and outputs.
    return [(t * 0.9 / load, p, o, m) for t, p, o, m in A.workload(kind, arrival, slack, seed)]


def job(a):
    blocks, load, arrival, kind, slack, rule, seed = a
    r = A.simulate(rule, workload(kind, arrival, slack, seed, blocks, load), blocks=blocks)
    return dict(blocks=blocks, load=load, arrival=arrival, kind=kind, slack=slack, rule=rule, seed=seed, **r)


if __name__ == "__main__":
    jobs = [(b, l, a, k, s, r, seed) for b, l, a in CELLS for k in A.MEAN_OUT for s in ("1x", "4x", "16x")
            for r in A.RULES for seed in range(A.SEEDS)]
    with Pool(5) as p:
        rows = p.map(job, jobs, chunksize=1)
    json.dump(rows, open(sys.argv[3], "w")); print(len(rows), "runs")
