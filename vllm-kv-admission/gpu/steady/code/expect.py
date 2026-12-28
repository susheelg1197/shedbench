"""CPU counts and modelled seconds for the code bursts. expect.py code VLLM_SRC ADMISSION_DIR"""
import json, pathlib, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, sys.argv[3])
import admission as A
W = json.load(open(pathlib.Path(__file__).with_name("windows_code.json")))
FITS = {"chat fit": (15.38, 1.205, .287), "long fit": (15.78, 1.021, .156), "both": (17.76, .583, .415)}
def job(a):
    s, k = a
    return a, A.simulate(s, [(0, p, o, o) for p, o in W[k]], blocks=2048, max_len=4096)
if __name__ == "__main__":
    with Pool(5) as p: G = dict(p.map(job, [(s, k) for s in ("default", "wm0.02", "wm0.05") for k in W], chunksize=1))
    for s in ("default", "wm0.02", "wm0.05"):
        r = [G[s, k] for k in W]; out = [sum(o for _, o in W[k]) for k in W]
        print(s, "stops", [x["preemptions"] for x in r], "recomputed %", [round(x["recomputed_pct"], 1) for x in r], "steps", [x["steps"] for x in r])
        for n, f in FITS.items():
            t = {q: [f[0] * G[q, k]["steps"] / 1e3 + f[1] * o / 1e3 + f[2] * (G[q, k]["scheduled"] - o) / 1e3 for k, o in zip(W, out)] for q in (s, "default")}
            print("   ", n, "seconds", [round(x) for x in t[s]], "time against default %", [round(100 * (x / y - 1), 1) for x, y in zip(t[s], t["default"])])
