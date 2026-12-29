"""Replay for the test of a request limit and the watermark together (LIMIT-AND-WATERMARK.md): caching on, blocks of 32 tokens.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/cpu-timing/expect_both.py work/src gpu/cpu-timing/results-limits/ROWS.jsonl"""
import json, os, statistics as st, sys
from multiprocessing import Pool
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "gpu/cpu-timing")]
G = "gpu/cpu-timing/"
if __name__ == "__main__": os.environ["XB"] = json.dumps(sys.argv[1:3])
SRC, ROWS = json.loads(os.environ["XB"])
os.environ["XS"] = json.dumps([SRC, ROWS, G + "cases_limits.json", G + "chat_windows.json", "/dev/null"])
import stairs as Z  # noqa: E402
A = Z.A; CREATE, BUILD = A.create_scheduler, A.build
S = ("default", "wm0.05", "seqs40", "seqs40+wm0.05", "seqs32", "seqs32+wm0.05", "seqs24", "seqs48+wm0.05", "seqs48")


def job(a):
    case, reqs, s = a; A.BLOCK = 32; log = []
    q = next((int(x[4:]) for x in s.split("+") if x.startswith("seqs")), 256); rule = next((x for x in s.split("+") if x.startswith("wm")), "default")
    A.create_scheduler = lambda **k: CREATE(**{**k, "max_num_seqs": q})

    def build(r, b, m, c):
        z = BUILD(r, b, m, c); assert z.scheduler_config.max_num_seqs == q; f = z.schedule

        def sch(*x, **k):
            o = f(*x, **k); n = list(o.num_scheduled_tokens.values()); log.append((sum(v == 1 for v in n), sum(v for v in n if v > 1))); return o
        z.schedule = sch; return z
    A.build = build
    r = A.simulate(rule, [(0, p, o, o) for p, o in reqs], blocks=1024, max_len=4096, prefix_caching=True)
    return (case, s), ([r["preemptions"], r["steps"], r["scheduled"]], log)


if __name__ == "__main__":
    C = {k: dict(requests=v["requests"], old=v["expected"]) for k, v in json.load(open(G + "cases_limits2.json")).items() if k[:4] in ("chat", "long")}
    f, c0, c1 = Z.fit()
    sec = lambda log: sum(f[n] + (c0 + c1 * m if m else 0) for n, m in log)
    with Pool(5) as p: E = dict(p.map(job, [(c, v["requests"], s) for c, v in C.items() for s in S], chunksize=1))
    for c, v in C.items():
        for k, x in v.pop("old").items():
            if k[:-3] in S: assert E[c, k[:-3]][0] == x, ("the replay changed", c, k)
        v["expected"] = {f"{s}|on": E[c, s][0] for s in (("default", "wm0.05", "seqs40", "seqs40+wm0.05") if c.startswith("long") else ("default", "wm0.05", "seqs32", "seqs32+wm0.05"))}
    for w in ("chat", "long"):
        for s in S:
            g = [100 * (sec(E[c, "default"][1]) / sec(E[c, s][1]) - 1) for c in C if c.startswith(w)]
            print(w, s, "stops", [E[c, s][0][0] for c in C if c.startswith(w)], "modelled", [round(x, 1) for x in g], f"mean {st.mean(g):+.1f}")
    json.dump(C, open(G + "cases_both.json", "w"))
