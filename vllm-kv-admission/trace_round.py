"""Azure trace round (PREDICTIONS-TRACE.md). usage: trace_round.py SRC OUT.json"""
import csv, datetime, json, os, random, sys
from multiprocessing import Pool

if sys.argv[1] not in ("trace", "cap", "gputrace"):  # admission.py reads the source path from argv[2]; workers inherit this argv
    sys.argv = [sys.argv[0], "trace", sys.argv[1], sys.argv[2]]
import admission as A  # noqa: E402

N, LOAD = 512, 1.1
HERE = os.path.dirname(os.path.abspath(__file__))


def rows(name):
    out = []
    for r in csv.DictReader(open(f"{HERE}/traces/AzureLLMInferenceTrace_{name}.csv")):
        t = datetime.datetime.fromisoformat(r["TIMESTAMP"][:26]).timestamp()
        out.append((t, int(r["ContextTokens"]), int(r["GeneratedTokens"])))
    return [r for r in out if r[2] > 0 and r[1] + 4096 <= A.MAX_LEN]


def workload(name, arrival, cap, seed):
    R = rows(name)
    i = random.Random(f"{name}-{seed}").randrange(len(R) - N)
    W = R[i:i + N]
    p, o = [r[1] for r in W], [r[2] if cap == "exact" else min(r[2], cap) for r in W]
    if arrival == "burst":
        t = [0] * N
    else:  # the trace's own gaps, rescaled so that the offered load is LOAD times what the pool can hold
        held = sum(o_ * (p_ + o_ / 2) for p_, o_ in zip(p, o)) / N  # token-steps per request
        rate = LOAD * A.BLOCKS * A.BLOCK / held
        span = W[-1][0] - W[0][0]
        t = [(r[0] - W[0][0]) / span * (N / rate) for r in W]
    return [(t_, p_, o_, o_ if cap == "exact" else cap) for t_, p_, o_ in zip(t, p, o)]


def job(a):
    name, arrival, cap, rule, seed = a
    return dict(trace=name, arrival=arrival, cap=cap, rule=rule, seed=seed, **A.simulate(rule, workload(name, arrival, cap, seed)))


if __name__ == "__main__":
    jobs = [(n, a, c, r, s) for n in ("conv", "code") for a in ("burst", "trace") for c in ("exact", 1000, 4096)
            for r in A.RULES for s in range(5)]
    with Pool(5) as p:
        out = p.map(job, jobs, chunksize=1)
    json.dump(out, open(sys.argv[3], "w")); print(len(out), "runs")
