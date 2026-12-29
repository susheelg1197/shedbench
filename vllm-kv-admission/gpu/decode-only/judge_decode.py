"""Judge the decode-only test (PLAN.md). usage: python judge_decode.py ROWS.jsonl"""
import collections, json, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
S = [("default", False), ("wm0.05", False), ("default", True), ("wm0.05", True)]
SETS = {w: [f"{w}-{d}" for d in range(3)] for w in ("chat", "long")}
ORDINARY = {("chat", False): 13.4, ("long", False): 14.7, ("chat", True): 3.8, ("long", True): 7.8}   # ../cpu-timing/RESULTS.md, same bursts
FLOOR = {("chat", False): 20, ("long", False): 15, ("chat", True): 5, ("long", True): 8}
T95 = 4.303     # two-sided 95%, 2 degrees of freedom: the three request sets are the units


def main(path):
    C = {}
    for l in open(path):
        r = json.loads(l); k = r["case"], str(r["rep"]), r["setting"], r["caching"]
        if k in C: raise SystemExit(f"two rows for {k}: decide by hand which one counts, and say so")
        assert r["decode"], k
        C[k] = r
    want = [(c, str(n), s, on) for w in SETS for c in SETS[w] for n in range(4) for s, on in S]
    assert not set(C) - set(want), sorted(set(C) - set(want))
    missing = [k for k in want if k not in C]
    wrong = [k for k in C if not (C[k]["lengths_ok"] and C[k]["ledger_ok"] and C[k]["completed"] == 128)]
    differ = [k for k in C if not C[k]["replay_ok"]]
    print(f"{len(want)} runs planned, {len(C)} there. Missing: {missing or 'none'}. Wrong lengths or token counts: {wrong or 'none'}. Differ from the replay: {differ or 'none'}")
    print("jobs per processor:", dict(collections.Counter(r["machine"]["name"] for k, r in C.items() if k[2:] == ("default", False))))
    if missing or wrong:
        print("NOT JUDGED"); return
    E, mean, model = json.load(open(os.path.join(HERE, "expected.json"))), {}, {}
    for on in (False, True):
        for w in SETS:
            g = {c: [100 * (C[c, str(n), "default", on]["seconds"] / C[c, str(n), "wm0.05", on]["seconds"] - 1) for n in range(4)] for c in SETS[w]}
            m = [st.mean(x) for x in g.values()]; h = T95 * st.stdev(m) / 3 ** .5; a = [x for x in g.values() for x in x]
            t = "on" if on else "off"
            mean[w, on] = st.mean(m)
            model[w, on] = st.mean(100 * (E[c][f"default|{t}|decode"][3] / E[c][f"wm0.05|{t}|decode"][3] - 1) for c in SETS[w])
            f = lambda s: st.mean(C[c, str(n), s, on]["ttft_mean"] for c in SETS[w] for n in range(4))
            print(f"caching {t}, {w}: gain {mean[w, on]:+.1f}%, sets {', '.join(f'{x:+.1f}' for x in m)}, 95% interval {mean[w, on] - h:+.1f} to {mean[w, on] + h:+.1f}, "
                  f"pairs {min(a):+.1f} to {max(a):+.1f}, modelled {model[w, on]:+.1f}%, ordinary server {ORDINARY[w, on]:+.1f}%; mean first token {f('default'):.0f} -> {f('wm0.05'):.0f} s")
    V = dict(D1=not differ, D2=all(mean[w, False] >= FLOOR[w, False] for w in SETS), D3=all(mean[w, True] >= FLOOR[w, True] for w in SETS),
             D4=all(mean[k] > ORDINARY[k] for k in mean), D5=all(abs(mean[k] - model[k]) <= 3 for k in mean))
    print(" | ".join(f"{k} {'HELD' if v else 'FAILED'}" for k, v in V.items()))


if __name__ == "__main__":
    main(sys.argv[1])
