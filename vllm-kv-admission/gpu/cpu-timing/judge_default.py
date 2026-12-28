"""Judge the test of a 2% default (DEFAULT-PLAN.md). usage: python judge_default.py ROWS.jsonl"""
import collections, json, statistics as st, sys
S = ("default", "wm0.02", "default-again", "wm0.05")
CASES = {w: [f"{w}-{d}" for d in range(3)] for w in ("chat", "long")}
T95 = 4.303     # two-sided 95%, 2 degrees of freedom: the three request sets are the units, not the repetitions


def main(path):
    C = {}
    for l in open(path):
        r = json.loads(l); k = r["case"], str(r["rep"]), r["setting"]
        if k in C: raise SystemExit(f"two rows for {k}: decide by hand which one counts, and say so")
        assert r["caching"], k
        C[k] = r
    want = [(c, str(n), s) for w in CASES for c in CASES[w] for n in range(4) for s in S]
    if set(C) - set(want): raise SystemExit(f"rows that were not planned: {sorted(set(C) - set(want))}")
    if len({(k[0], k[1], r["machine"]["name"]) for k, r in C.items()}) != len({k[:2] for k in C}): raise SystemExit("a job ran on two machines")
    print("jobs per processor and set:", dict(sorted(collections.Counter((r["machine"]["name"], k[0]) for k, r in C.items() if k[2] == "default").items())))
    missing = [k for k in want if k not in C]
    wrong = [k for k in want if k in C and not (C[k]["replay_ok"] and C[k]["lengths_ok"] and C[k]["ledger_ok"])]
    if any(not r["replay_ok"] for r in C.values()): print("M4 FAILED: a run differs from the replay")
    print(f"{len(want)} runs planned, {len(want) - len(missing)} there. Missing: {missing or 'none'}. Differ from the replay, or wrong lengths: {wrong or 'none'}")
    if missing or wrong:
        print("NOT JUDGED"); return None
    # the default's time is the mean of its two runs in the same job
    base = lambda c, n: (C[c, n, "default"]["seconds"] + C[c, n, "default-again"]["seconds"]) / 2
    G, V = {}, {}
    for w in CASES:
        noise = [100 * (C[c, str(n), "default-again"]["seconds"] / C[c, str(n), "default"]["seconds"] - 1) for c in CASES[w] for n in range(4)]
        print(f"{w}: the default against itself {st.mean(noise):+.1f}% ({min(noise):+.1f} to {max(noise):+.1f})")
        for s in ("wm0.02", "wm0.05"):
            g = G[w, s] = {c: [100 * (base(c, str(n)) / C[c, str(n), s]["seconds"] - 1) for n in range(4)] for c in CASES[w]}
            m = [st.mean(x) for x in g.values()]; h = T95 * st.stdev(m) / 3 ** .5; a = [x for v in g.values() for x in v]
            print(f"{w} {s}: mean gain {st.mean(m):+.1f}%, sets {', '.join(f'{x:+.1f}' for x in m)}, 95% interval {st.mean(m) - h:+.1f} to {st.mean(m) + h:+.1f}, above zero in {sum(x > 0 for x in a)} of 12")
    mean = {k: st.mean(st.mean(x) for x in g.values()) for k, g in G.items()}
    up = {k: sum(x > 0 for v in g.values() for x in v) for k, g in G.items()}
    V["M1"] = up["chat", "wm0.02"] >= 10 and up["long", "wm0.02"] >= 10
    V["M2"] = mean["chat", "wm0.02"] >= 2 and mean["long", "wm0.02"] >= 4
    V["M3"] = all(abs(mean[w, "wm0.02"] - mean[w, "wm0.05"]) <= 2 for w in CASES)
    V["M4"] = True      # reached only if every count agrees
    print(" | ".join(f"{k} {'HELD' if v else 'FAILED'}" for k, v in V.items()))
    return V


if __name__ == "__main__":
    main(sys.argv[1])
