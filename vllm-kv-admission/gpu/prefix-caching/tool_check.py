"""python check.py K : runs K/try_your_load.py's replay on the timed bursts with caching on and compares with the GPU"""
import json, os, sys, statistics as st
from multiprocessing import Pool
K = os.path.abspath(sys.argv[1]); sys.path.insert(0, K); import try_your_load as T
cases = json.load(open(K + "/gpu/prefix-caching/bursts/cases.json")); gpu = [json.loads(l) for l in open(K + "/gpu/prefix-caching/bursts/results_bursts.jsonl")]
O = dict(vllm=K + "/work/src" if os.path.isdir(K + "/work/src") else os.environ["VLLM_SRC"], cache_tokens=32768, no_prefix_caching=False, max_num_batched_tokens=8192, max_num_seqs=256)
S = {"default": 0, "wm0.02": 0.02, "wm0.05": 0.05}
if __name__ == "__main__":
    print("request row:", cases[0]["requests"][0], "expected:", cases[0]["expected"]["default"])
    jobs = [(c, s) for c in cases for s in S]
    with Pool(4, initializer=T.quiet) as p: R = p.map(T.replay, [(S[s], ("t4", 1, 1), O, [(0.0, r[0], r[1]) for r in c["requests"]]) for c, s in jobs], chunksize=1)
    R = {(c["work"], c["seed"], s): r for (c, s), r in zip(jobs, R)}; same = 0; G = {}
    for k, r in R.items():
        g = [x for x in gpu if (x["work"], x["seed"], x["setting"]) == k]; same += all(x["preemptions_run"] == r["stops"] and x["steps_run"] == r["steps"] for x in g); G[k] = st.mean(x["tok_per_s"] for x in g)
    print("same stops and steps:", same, "of", len(R))
    for w in ("chat", "long"):
        print(w, "default tok/s, tool against GPU:", [f"{R[w,d,'default']['tok_s']:.0f}/{G[w,d,'default']:.0f} ({100*(R[w,d,'default']['tok_s']/G[w,d,'default']-1):+.1f}%)" for d in range(3)])
        for s in ("wm0.02", "wm0.05"):
            a = [100 * (R[w, d, s]["tok_s"] / R[w, d, "default"]["tok_s"] - 1) for d in range(3)]; b = [100 * (G[w, d, s] / G[w, d, "default"] - 1) for d in range(3)]
            print(w, s, "tool", [round(x, 1) for x in a], f"mean {st.mean(a):+.1f} | GPU", [round(x, 1) for x in b], f"mean {st.mean(b):+.1f}")
        for s in S: print("   median first token", w, s, "tool", round(st.mean(R[w, d, s]["first_token_p50"] for d in range(3)), 1), "GPU", round(st.mean(x["ttft_p50"] for x in gpu if x["work"] == w and x["setting"] == s), 1))
