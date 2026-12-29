"""Judge request limits against the watermark (LIMITS-PLAN.md). usage: python judge_limits.py ROWS.jsonl"""
import collections, json, statistics as st, sys
SETS = {"chat": ["chat-0", "chat-1", "chat-2"], "long": ["long-0", "long-1", "long-2"], "equal": ["equal-0"]}
S = {"chat": ("wm0.05", "seqs26", "seqs32"), "long": ("wm0.05", "seqs26", "seqs32"), "equal": ("wm0.05", "seqs25", "seqs23")}
T95 = 4.303     # two-sided 95%, 2 degrees of freedom: the three request sets are the units


def main(path):
    C = {}
    for l in open(path):
        r = json.loads(l); k = r["case"], str(r["rep"]), r["setting"]
        if k in C: raise SystemExit(f"two rows for {k}: decide by hand which one counts, and say so")
        assert r["caching"], k
        C[k] = r
    want = [(c, str(n), s) for w in SETS for c in SETS[w] for n in range(4) for s in ("default", *S[w])]
    if set(C) - set(want): raise SystemExit(f"rows that were not planned: {sorted(set(C) - set(want))}")
    if len({(k[0], k[1], r["machine"]["name"]) for k, r in C.items()}) != len({k[:2] for k in C}): raise SystemExit("a job ran on two machines")
    print("jobs per processor:", dict(collections.Counter(r["machine"]["name"] for k, r in C.items() if k[2] == "default")))
    missing = [k for k in want if k not in C]
    wrong = [k for k in want if k in C and not (C[k]["replay_ok"] and C[k]["lengths_ok"] and C[k]["ledger_ok"])]
    print(f"{len(want)} runs planned, {len(want) - len(missing)} there. Missing: {missing or 'none'}. Differ from the replay, or wrong lengths: {wrong or 'none'}")
    if missing or wrong:
        print("NOT JUDGED"); return None
    G = {(w, s): {c: [100 * (C[c, str(n), "default"]["seconds"] / C[c, str(n), s]["seconds"] - 1) for n in range(4)] for c in SETS[w]} for w in SETS for s in S[w]}

    def show(name, by_set):
        m = [st.mean(v) for v in by_set.values()]; a = [x for v in by_set.values() for x in v]
        h = f", 95% interval {st.mean(m) - T95 * st.stdev(m) / 3 ** .5:+.1f} to {st.mean(m) + T95 * st.stdev(m) / 3 ** .5:+.1f}" if len(m) == 3 else " (one set: no interval)"
        print(f"{name}: {st.mean(m):+.1f}, sets {', '.join(f'{x:+.1f}' for x in m)}{h}, jobs {min(a):+.1f} to {max(a):+.1f}, above zero in {sum(x > 0 for x in a)} of {len(a)}")
        return st.mean(m)
    mean = {k: show(f"{k[0]} {k[1]}, gain over the default in %", g) for k, g in G.items()}
    D = {}
    for w in SETS:
        for s in S[w][1:]:
            D[w, s] = show(f"{w}: 5% ahead of {s}, points", {c: [a - b for a, b in zip(G[w, "wm0.05"][c], G[w, s][c])] for c in SETS[w]})
    V = {"L1": D["long", "seqs26"] >= 2, "L2": D["chat", "seqs32"] >= 0.5, "L3": abs(D["chat", "seqs26"]) <= 2 and abs(D["long", "seqs32"]) <= 2,
         "L4": mean["equal", "wm0.05"] >= 4, "L5": -D["equal", "seqs25"] >= 1, "L6": True}     # L6: reached only if every count agrees
    print(" | ".join(f"{k} {'HELD' if v else 'FAILED'}" for k, v in V.items()))
    return V


if __name__ == "__main__":
    main(sys.argv[1])
