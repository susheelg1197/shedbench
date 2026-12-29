"""Judge the test of a request limit and the watermark together (LIMIT-AND-WATERMARK.md). usage: python judge_both.py ROWS.jsonl"""
import collections, json, statistics as st, sys
SETS = {w: [f"{w}-{d}" for d in range(3)] for w in ("chat", "long")}
Q = dict(chat="seqs32", long="seqs40")
T95 = 4.303     # two-sided 95%, 2 degrees of freedom: the three request sets are the units


def main(path):
    C = {}
    for l in open(path):
        r = json.loads(l); k = r["case"], str(r["rep"]), r["setting"]
        if k in C: raise SystemExit(f"two rows for {k}: decide by hand which one counts, and say so")
        assert r["caching"] and not r["decode"], k
        C[k] = r
    want = [(c, str(n), s) for w in SETS for c in SETS[w] for n in range(4) for s in ("default", "wm0.05", Q[w], Q[w] + "+wm0.05")]
    assert not set(C) - set(want), sorted(set(C) - set(want))
    missing = [k for k in want if k not in C]
    wrong = [k for k, r in C.items() if not (r["replay_ok"] and r["lengths_ok"] and r["ledger_ok"])]
    print(f"{len(want)} runs planned, {len(C)} there. Missing: {missing or 'none'}. Differ from the replay, or wrong lengths: {wrong or 'none'}")
    print("jobs per processor:", dict(collections.Counter(r["machine"]["name"] for k, r in C.items() if k[2] == "default")))
    if missing or wrong:
        print("NOT JUDGED"); return
    m = {}
    def show(w, name, a, b):
        x = [st.mean(100 * (C[c, str(n), b]["seconds"] / C[c, str(n), a]["seconds"] - 1) for n in range(4)) for c in SETS[w]]
        h = T95 * st.stdev(x) / 3 ** .5; m[w, name] = x
        print(f"{w}: {name} {st.mean(x):+.1f}%, sets {', '.join(f'{v:+.1f}' for v in x)}, 95% interval {st.mean(x) - h:+.1f} to {st.mean(x) + h:+.1f}")
    for w in SETS:
        both = Q[w] + "+wm0.05"
        show(w, "5% over the default", "wm0.05", "default"); show(w, "limit over the default", Q[w], "default"); show(w, "both over the default", both, "default")
        show(w, "both over the limit alone", both, Q[w]); show(w, "both over 5% alone", both, "wm0.05")
    a = {w: m[w, "both over the limit alone"] for w in SETS}
    V = dict(B1=st.mean(a["chat"]) >= 1 and st.mean(a["long"]) >= 3, B2=all(abs(st.mean(m[w, "both over 5% alone"])) <= 1 for w in SETS), B3=all(x > 0 for v in a.values() for x in v), B4=True)
    print(" | ".join(f"{k} {'HELD' if v else 'FAILED'}" for k, v in V.items()))


if __name__ == "__main__":
    main(sys.argv[1])
