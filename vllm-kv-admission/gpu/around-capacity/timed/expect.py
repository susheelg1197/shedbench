"""What the replay says about the timed runs on the CPU server (PLAN.md): chat and long answers at 1.2 times capacity, prefix caching on, clock and factor of ../../cpu-timing/STEADY-PREDICTED.md.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/around-capacity/timed/expect.py work/src OUT.json"""
import json, os, sys
from multiprocessing import Pool
HERE = ROOT = os.path.dirname(os.path.abspath(__file__)); CPU = os.path.join(HERE, "..", "..", "cpu-timing"); sys.path[:0] = [CPU, os.getcwd()]
if __name__ == "__main__": os.environ["XT"] = json.dumps(sys.argv[1:3])
SRC, OUT = json.loads(os.environ["XT"]); sys.argv = ["x", "steady", SRC, "-"]
text = open(os.path.join(CPU, "predict_steady.py")).read().split('if __name__ == "__main__":')[0]
assert text.count('"above"') == 1
exec(text.replace('"above"', "NOW[0]").replace('os.path.join(HERE, "chat_windows.json")', 'os.path.join(HERE, "chat_sets.json")'))
NOW = [None]; W = ("default", "wm0.02", "wm0.05")


def job(a):
    NOW[0] = 1.2; w = a[0]
    r = run((w, a[1], a[2], True, *dict(long=((.0279, .00234, .00119), 2.8), chat=((.0268, .00254, .00127), 3.0))[w], 32))
    return dict(work=w, **{k: r[k] for k in ("seed", "setting", "tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "pause_max", "preemptions", "waiting_end")})


if __name__ == "__main__":
    L = ("chat", "long"); SETS = dict(chat=range(100, 112), long=range(10, 22))          # new sets, no overlap with each other
    with Pool(6) as p: out = p.map(job, [(l, d, s) for l in L for d in SETS[l] for s in W], chunksize=1)
    json.dump(out, open(OUT, "w")); G = {(r["work"], r["seed"], r["setting"]): r for r in out}
    for l in L:
        D = SETS[l]
        for s in W:
            m = lambda k: sum(G[l, d, s][k] for d in D) / len(D)
            print(l, s, "tok/s %.1f, first token mean %.2f median %.2f p99 %.1f, pause %.1f, stops %.1f, sets with stops %d" % (*map(m, ("tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "pause_max", "preemptions")), sum(G[l, d, s]["preemptions"] > 0 for d in D)))
        for s in W[1:]:
            print("  ", s, "tok/s %:", [round(100 * (G[l, d, s]["tok_per_s"] / G[l, d, "default"]["tok_per_s"] - 1), 1) for d in D]); print("      mean first token, s:", [round(G[l, d, s]["ttft_mean"] - G[l, d, "default"]["ttft_mean"], 2) for d in D])
