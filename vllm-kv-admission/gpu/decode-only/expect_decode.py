"""Replay the six bursts on a decode-only server: vLLM's DecodeBenchConnector delivers every prompt ready-made, once.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/decode-only/expect_decode.py work/src OUT.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], "x", SRC]
import admission as A  # noqa: E402
A.BLOCK = 32
CREATE, BUILD = A.create_scheduler, A.build


def job(a):
    case, reqs, setting, on, decode = a
    A.create_scheduler = (lambda **k: CREATE(use_kv_connector="DecodeBenchConnector", **k)) if decode else CREATE
    log, lost, keep = [], [0, 0], []

    def build(rule, blocks, max_len, _):
        s = BUILD(rule, blocks, max_len, on)            # the caching setting of this run, whatever simulate() was told
        assert s.kv_cache_manager.enable_caching == on
        assert type(s.connector).__name__ == ("DecodeBenchConnector" if decode else "NoneType")
        schedule, preempt = s.schedule, s._preempt_request

        def schedule_(*x, **k):
            o = schedule(*x, **k)
            n = list(o.num_scheduled_tokens.values())
            log.append([sum(1 for v in n if v == 1), sum(v for v in n if v > 1)])
            return o

        def preempt_(r, *x, **k):
            lost[0] += 1; lost[1] += r.num_computed_tokens
            return preempt(r, *x, **k)
        s.schedule, s._preempt_request = schedule_, preempt_
        keep.append(s)
        return s
    A.build = build
    # prefix_caching=True only switches off simulate()'s own ledger, which counts whole prompts; ours follows
    A.simulate(setting, [(0, p, o, o) for p, o in reqs], blocks=1024, max_len=4096, prefix_caching=True)
    total = sum(x + y for x, y in log)
    needed = sum(o if decode else p + o - 1 for p, o in reqs)
    assert total == needed + lost[1] if not on else needed <= total <= needed + lost[1], (case, setting, on, decode, total, needed, lost)
    return case, f"{setting}|{'on' if on else 'off'}|{'decode' if decode else 'mixed'}", [lost[0], len(log), total], log


if __name__ == "__main__":
    C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../cpu-timing/cases_default.json")))
    C = {k: v for k, v in C.items() if k.split("-")[0] in ("chat", "long")}
    jobs = [(c, v["requests"], s, on, d) for c, v in C.items() for s in ("default", "wm0.02", "wm0.05") for on in (False, True) for d in (False, True)]
    with Pool(5) as p:
        rows = p.map(job, jobs, chunksize=1)
    for c, k, r, _ in rows:
        old = C[c]["expected"].get(k.removesuffix("|mixed"))
        assert not k.endswith("mixed") or old in (None, r), ("the ordinary server's replay changed", c, k, old, r)
    # cost of a step, a one-token part and any other token, in ms: fitted earlier on ordinary CPU runs (STEADY-PREDICTED.md)
    COST = {"chat": (26.8, 2.54, 1.27), "long": (27.9, 2.34, 1.19)}
    out = {}
    for c, k, r, log in rows:
        a, b, d = COST[c.split("-")[0]]
        out.setdefault(c, {})[k] = r + [round(sum(a + b * x + d * y for x, y in log) / 1000, 1)]
    json.dump(out, open(OUT, "w"), indent=0)
    for server in ("mixed", "decode"):
        for on in ("off", "on"):
            for w in ("chat", "long"):
                g = {s: [100 * (out[f"{w}-{d}"][f"default|{on}|{server}"][3] / out[f"{w}-{d}"][f"{s}|{on}|{server}"][3] - 1) for d in range(3)] for s in ("wm0.02", "wm0.05")}
                stops = [[out[f"{w}-{d}"][f"{s}|{on}|{server}"][0] for d in range(3)] for s in ("default", "wm0.02", "wm0.05")]
                print(server, "caching", on, w, "stops", stops, "modelled gain", {s: [round(x, 1) for x in v] for s, v in g.items()})
