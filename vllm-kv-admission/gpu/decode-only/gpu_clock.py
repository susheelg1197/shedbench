"""A decode-only server priced with the T4's recorded step times: ../prefix-caching/held_clock.py, with prompts delivered by DecodeBenchConnector.
The delivery itself is free here. usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/decode-only/gpu_clock.py work/src"""
import json, os, statistics as st, sys
from multiprocessing import Pool
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.abspath("gpu/prefix-caching"), os.getcwd()]
import held_clock as H  # noqa: E402
A, CREATE, BUILD = H.A, H.A.create_scheduler, H.A.build


def job(a):
    decode, pc, *rest = a
    if not decode:
        return a, H.job((pc, *rest))[1]
    A.create_scheduler = lambda **k: CREATE(use_kv_connector="DecodeBenchConnector", **k)

    def build(rule, blocks, max_len, _):        # the real caching setting; simulate() is told "on" only to skip its ledger of whole prompts
        s = BUILD(rule, blocks, max_len, pc)
        assert s.kv_cache_manager.enable_caching == pc and type(s.connector).__name__ == "DecodeBenchConnector"
        return s
    A.build = build
    try: return a, H.job((True, *rest))[1]
    finally: A.create_scheduler, A.build = CREATE, BUILD


if __name__ == "__main__":
    W, S = list(H.REC), ("default", "wm0.02", "wm0.05")
    J = [(False, False, w, s, d) for w in W for s in (*S, "full") for d in range(3)] + [(False, True, w, s, d) for w in W for s in S for d in range(3)]
    J += [(True, c, w, s, d) for c in (False, True) for w in W for s in S for d in (*range(3), *range(100, 112))]
    with Pool(4) as p: T = dict(p.map(job, J, chunksize=1))
    fit = {k[1:]: v for k, v in T.items() if not k[0]}
    out = {}
    print("| Server | Caching | Workload | Request sets | 2% | 5% |\n|---|---|---|---|---|---|")
    for decode, D in ((False, range(3)), (True, range(3)), (True, range(100, 112))):
        for c in (False, True):
            for w in W:
                o = []
                for s in S[1:]:
                    m = []
                    for form in H.C.FORMS:
                        _, sec = H.clock(fit, w, form)
                        g = [100 * (sec(T[decode, c, w, "default", d]) / sec(T[decode, c, w, s, d]) - 1) for d in D]
                        out[f"{'decode' if decode else 'mixed'}|{'on' if c else 'off'}|{w}|{len(g)}|{s}|{form}"] = g; m.append(st.mean(g))
                    o.append(f"{min(m):+.1f} to {max(m):+.1f}%")
                print(f"| {'decode only' if decode else 'ordinary'} | {'on' if c else 'off'} | {w} | {len(D)} | {' | '.join(o)} |")
    json.dump(out, open("gpu/decode-only/gpu_clock.json", "w"), indent=0)
