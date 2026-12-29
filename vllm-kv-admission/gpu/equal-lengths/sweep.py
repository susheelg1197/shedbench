"""The same load at 101 cache sizes. usage (in vllm-kv-admission): work/venv/bin/python gpu/equal-lengths/sweep.py work/src OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("EQ", json.dumps(sys.argv[1:3])); SRC, OUT = json.loads(os.environ["EQ"]); sys.argv = ["x", SRC]
import replay as R  # noqa: E402
RULES = ("default", "wm0.02", "wm0.05", "full")


def job(a):
    c, b, rule = a; Q, stops, _ = R.replay(rule, b, [(156, 64)], caching=c); Q = [q for q in Q if q != [0, 0]]
    return dict(caching=c, blocks=b, rule=rule, steps=len(Q), tokens=sum(t for _, t in Q), stops=stops, running=max(r for r, _ in Q))


if __name__ == "__main__":
    with Pool(6) as p: json.dump(p.map(job, [(c, b, r) for c in (False, True) for b in [1716, *range(1600, 2401, 8)] for r in RULES], chunksize=4), open(OUT, "w"))
