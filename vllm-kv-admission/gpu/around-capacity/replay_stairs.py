"""What does a small watermark cost near capacity? vLLM's scheduler with prefix caching on and the T4's recorded step times; no model, no GPU (STAIRS.md).
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/around-capacity/replay_stairs.py work/src conv.csv OUT.json [SETS]
conv.csv: https://github.com/Azure/AzurePublicDataset, data/AzureLLMInferenceTrace_conv.csv"""
import csv, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); CPU = os.path.join(HERE, "..", "cpu-timing"); sys.path[:0] = [CPU, os.getcwd()]
if __name__ == "__main__":
    os.environ["XA"] = json.dumps([sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 36])
SRC, CSV, OUT, SETS = json.loads(os.environ["XA"]); sys.argv = ["x", "steady", SRC, "-"]
text = open(os.path.join(CPU, "predict_steady.py")).read().split('if __name__ == "__main__":')[0]
for a, b in (('"above"', "NOW[0]"), ('json.load(open(os.path.join(HERE, "chat_windows.json")))', "WINDOWS"),
    ("clock[0] += ca + cb * x + cc * (sum(n) - x)", "o1 = sum(v == 1 for v in n); clock[0] += step_s(work, o1, sum(n) - o1)")):
    assert text.count(a) == 1; text = text.replace(a, b)
R = [(int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(CSV))]
R = [x for x in R if x[1] > 0 and x[0] <= 3000]; SIZE = 487
WINDOWS = {str(k): R[k * SIZE:(k + 1) * SIZE] for k in range(SETS)}; assert all(len(v) == SIZE for v in WINDOWS.values())   # consecutive, no overlap
FIT = json.load(open(os.path.join(HERE, "..", "prefix-caching", "stairs_fit.json"))); FIT["chat"] = FIT["steady"]     # recorded T4 steps


def step_s(w, n, m):
    F, G = FIT[w]
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


exec(text)
NOW = [None]; LOADS = (.85, 1.0, 1.1, 1.2); W = ("default", "wm0.02", "wm0.05")
CLOCK = dict(chat=(15.38e-3, 1.205e-3, .287e-3), long=(15.78e-3, 1.021e-3, .156e-3))     # ms per step, per output token, per other token: the T4's


def job(a):
    NOW[0] = a[0]
    r = run((a[1], a[2], a[3], True, CLOCK[a[1]], 1, 16))
    return {k: r[k] for k in ("work", "seed", "setting", "tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "pause_max", "preemptions", "steps", "waiting_start", "waiting_end", "ttft_censored")} | dict(load=a[0])


if __name__ == "__main__":
    with Pool(6) as p: out = p.map(job, [(l, w, d, s) for l in LOADS for w in ("chat", "long") for d in range(SETS) for s in W], chunksize=4)
    json.dump(out, open(OUT, "w"))
    print(len(out), "runs")
