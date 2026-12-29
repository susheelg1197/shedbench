"""Code completion near capacity: the replay of replay.py on Azure's 2023 code trace (STAIRS.md).
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/around-capacity/replay_code_stairs.py work/src code.csv OUT.json [capacity]
code.csv: https://github.com/Azure/AzurePublicDataset, data/AzureLLMInferenceTrace_code.csv. "capacity" only measures what the default can serve."""
import csv, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); CPU = os.path.join(HERE, "..", "cpu-timing"); sys.path[:0] = [CPU, os.getcwd()]
if __name__ == "__main__": os.environ["XB"] = json.dumps([*sys.argv[1:4], len(sys.argv) > 4])
SRC, CSV, OUT, PROBE = json.loads(os.environ["XB"]); sys.argv = ["x", "steady", SRC, "-"]
text = open(os.path.join(CPU, "predict_steady.py")).read().split('if __name__ == "__main__":')[0]
for a, b in (('"above"', "NOW[0]"), ('json.load(open(os.path.join(HERE, "chat_windows.json")))', "WINDOWS"),
    ("clock[0] += ca + cb * x + cc * (sum(n) - x)", "o1 = sum(v == 1 for v in n); clock[0] += step_s(work, o1, sum(n) - o1)")):
    assert text.count(a) == 1; text = text.replace(a, b)
R = [(int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(CSV))]
R = [x for x in R if x[1] > 0 and x[0] <= 3000]
FIT = json.load(open(os.path.join(HERE, "..", "prefix-caching", "stairs_fit.json"))); FIT["chat"] = FIT["steady"]     # recorded T4 steps


def step_s(w, n, m):
    F, G = FIT[w]
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


exec(text)
S.CAPACITY["chat"] = 70 if PROBE else json.load(open(os.path.join(HERE, "code_capacity_stairs.json")))["output_tokens_per_s"]
NOW = [None]; W = ("default", "wm0.02", "wm0.05"); LOADS = (.85, 1.0, 1.1, 1.3)


def windows(size): return {str(k): R[k * size:(k + 1) * size] for k in range(len(R) // size)}
SIZE = 1200 if PROBE else 600
WINDOWS = windows(SIZE); SETS = len(WINDOWS)


def job(a):
    NOW[0] = a[0]
    r = run(("chat", a[1], a[2], True, (15.38e-3, 1.205e-3, .287e-3), 1, 16))
    return {k: r[k] for k in ("seed", "setting", "tok_per_s", "offered_tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "pause_max", "preemptions", "steps", "waiting_start", "waiting_end", "running_mean")} | dict(work="code", load=a[0])


if __name__ == "__main__":
    with Pool(6) as p:
        if PROBE:
            for r in p.map(job, [(2.0, d, "default") for d in range(SETS)], chunksize=1): print({k: round(v, 1) if isinstance(v, float) else v for k, v in r.items()})
        else:
            out = p.map(job, [(l, d, s) for l in LOADS for d in range(SETS) for s in W], chunksize=2); json.dump(out, open(OUT, "w")); print(len(out), "runs,", SETS, "sets")
