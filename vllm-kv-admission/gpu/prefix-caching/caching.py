"""The timed bursts with prefix caching off and on, vLLM's scheduler on a CPU.
usage (in llmserve/findings/vllm-kv-admission or shedbench/vllm-kv-admission): python caching.py VLLM_SRC OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
LOOSE = {"long": 2048, "chat": 1000}
FIT = {"long": (15.78, 1.021, 0.156), "chat": (15.38, 1.205, 0.287)}


def job(a):
    pc, work, setting, seed = a
    q = R.requests(work, seed, 128)
    loose = setting == "full-loose"
    r = A.simulate("full" if loose else setting, [(0, p, o, LOOSE[work] if loose else o) for p, o in q],
                   blocks=2048, max_len=4096, prefix_caching=pc)
    out = sum(o for _, o in q)
    f = FIT[work]
    sec = (f[0] * r["steps"] + f[1] * out + f[2] * (r["scheduled"] - out)) / 1000
    return dict(caching=pc, work=work, setting=setting, seed=seed, stops=r["preemptions"], steps=r["steps"],
                scheduled=r["scheduled"], repeated_pct=r["recomputed_pct"], out=out, seconds=sec)


if __name__ == "__main__":
    jobs = [(pc, w, s, d) for pc in (False, True) for w in LOOSE for s in ("default", "wm0.02", "wm0.05", "full", "full-loose") for d in range(3)]
    with Pool(5) as p:
        rows = p.map(job, jobs, chunksize=1)
    json.dump(rows, open(OUT, "w"), indent=0)
    G = {(r["caching"], r["work"], r["setting"], r["seed"]): r for r in rows}
    print("| Workload | Setting | Caching | Stops | Repeated work % | Steps | Modelled tokens/s against the default, each set |")
    print("|---|---|---|---|---|---|---|")
    for w in LOOSE:
        for s in ("default", "wm0.02", "wm0.05", "full", "full-loose"):
            for pc in (False, True):
                g = [G[pc, w, s, d] for d in range(3)]
                b = [G[pc, w, "default", d] for d in range(3)]
                gain = [100 * (y["seconds"] / x["seconds"] - 1) for x, y in zip(g, b)]
                m = lambda k: sum(x[k] for x in g) / 3
                print(f"| {w} | {s} | {'on' if pc else 'off'} | {m('stops'):.0f} | {m('repeated_pct'):.1f} | {m('steps'):.0f} | "
                      f"{sum(gain) / 3:+.1f} ({', '.join(f'{x:+.1f}' for x in gain)}) |")
