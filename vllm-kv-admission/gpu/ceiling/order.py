"""Real vLLM scheduler, caching on, same bursts in another order: how much of the ceiling is the order of requests?
usage (in llmserve/findings/vllm-kv-admission): VENV/python order.py VLLM_SRC CASES.json OUT.json"""
import json, os, random, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__": os.environ["XO"] = json.dumps(sys.argv[1:4])
SRC, F, OUT = json.loads(os.environ["XO"])
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
FIT = {"long": (15.78e-3, 1.021e-3, 0.156e-3 * 1.32), "chat": (15.38e-3, 1.205e-3, 0.287e-3 * 1.05)}


def job(a):
    case, order, s, q = a
    if order == "longest first": q = sorted(q, key=lambda x: -x[1])
    elif order == "shortest first": q = sorted(q, key=lambda x: x[1])
    elif order != "as sent": q = random.Random(order).sample(q, len(q))
    A.BLOCK = 32
    r = A.simulate(s, [(0, p, o, o) for p, o in q], blocks=1024, max_len=4096, prefix_caching=True)
    a, b, c = FIT[case.split("-")[0]]; out = sum(o for _, o in q)
    return dict(case=case, order=str(order), setting=s, stops=r["preemptions"], steps=r["steps"], scheduled=r["scheduled"], seconds=a * r["steps"] + b * out + c * (r["scheduled"] - out))


if __name__ == "__main__":
    C = {k: v["requests"] for k, v in json.load(open(F)).items() if k[:4] != "code"}
    J = [(c, o, s, q) for c, q in C.items() for o in ["as sent", "longest first", "shortest first"] + list(range(10)) for s in ("default", "wm0.05")]
    with Pool(5) as p: X = p.map(job, J, chunksize=1)
    json.dump(X, open(OUT, "w"), indent=0)
    T = {(x["case"], x["order"], x["setting"]): x for x in X}
    for w in ("long", "chat"):
        K = [c for c in C if c.startswith(w)]
        for s in ("default", "wm0.05"):
            for o in ("as sent", "longest first", "shortest first"):
                g = [100 * (T[c, "as sent", s]["seconds"] / T[c, o, s]["seconds"] - 1) for c in K]
                print(w, s, o, "steps", [T[c, o, s]["steps"] for c in K], "stops", [T[c, o, s]["stops"] for c in K], "gain over as sent", [f"{x:+.1f}" for x in g], f"mean {sum(g)/3:+.1f}%")
        for c in K:
            g = [100 * (T[c, str(k), "default"]["seconds"] / T[c, str(k), "wm0.05"]["seconds"] - 1) for k in range(10)]
            z = [T[c, str(k), "wm0.05"]["seconds"] for k in range(10)]
            print(c, "ten shuffles: 5% gains", f"{min(g):+.1f} to {max(g):+.1f}, mean {sum(g)/10:+.1f}%;", "time under 5% differs by", f"{100*(max(z)/min(z)-1):.0f}%")
