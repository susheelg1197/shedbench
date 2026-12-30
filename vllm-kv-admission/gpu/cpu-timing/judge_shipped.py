"""Judge SHIPPED-PLAN.md. usage: python judge_shipped.py out.jsonl ..."""
import json, statistics as st, sys
SETS = {"chat": (0, 1, 2, 3, 4, 6, 7, 8), "long": tuple(range(8))}; NAMES = ("default", "default-again", "wm0.02", "wm0.05"); C = {}
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)):
        _, w, d = r["case"].split("-"); s, b = r["setting"].split("+bs"); k = w, int(d), s
        assert b == "128" and k not in C, ("two rows or wrong blocks", k); assert r["lengths_ok"] and r["ledger_ok"] and r["caching"] and r["load"] is None, ("bad row", k); C[k] = r
miss = [(w, d, s) for w in SETS for d in SETS[w] for s in NAMES if (w, d, s) not in C]
assert not miss, ("NOT JUDGED, missing", miss)
assert all(len({C[w, d, s]["machine"]["name"] for s in NAMES}) == 1 for w in SETS for d in SETS[w])


def ci(x):
    h = 2.365 * st.stdev(x) / 8 ** .5; return st.mean(x), st.mean(x) - h, st.mean(x) + h


def v(w, d, s, k="tok_per_s"): return C[w, d, s]["window"][k]
def base(w, d, k="tok_per_s"): return (v(w, d, "default", k) + v(w, d, "default-again", k)) / 2


G = {(w, s): [100 * (v(w, d, s) / base(w, d) - 1) for d in SETS[w]] for w in SETS for s in NAMES[2:]}
print("| Workload | Setting | Tokens/s | Gain in each set | Mean (95% interval) | Requests stopped | Median first token, change | Longest pause, mean |\n|---|---|---|---|---|---|---|---|")
for w in SETS:
    D = SETS[w]; B = [base(w, d) for d in D]
    print(f"| {w} | default (mean of two runs) | {st.mean(B):.1f} | | | {sum(base(w, d, 'preemptions_run') for d in D):.0f} | {st.mean(base(w, d, 'ttft_p50') for d in D):.1f} s | {st.mean(base(w, d, 'pause_max') for d in D):.1f} s |")
    for s in NAMES[2:]:
        m, lo, hi = ci(G[w, s]); q = ci([v(w, d, s, "ttft_p50") - base(w, d, "ttft_p50") for d in D])
        print(f"| {w} | {s[2:]} | {st.mean(v(w, d, s) for d in D):.1f} | {', '.join(f'{x:+.1f}' for x in G[w, s])} | {m:+.1f}% ({lo:+.1f} to {hi:+.1f}) | {sum(v(w, d, s, 'preemptions_run') for d in D):.0f} | {q[0]:+.1f} s ({q[1]:+.1f} to {q[2]:+.1f}) | {st.mean(v(w, d, s, 'pause_max') for d in D):.1f} s |")
noise = [100 * (v(w, d, "default-again") / v(w, d, "default") - 1) for w in SETS for d in SETS[w]]
print(f"\nThe same default run twice differed by {st.mean(map(abs, noise)):.1f}% on average, at most {max(map(abs, noise)):.1f}%.\n")
c2, l2, l5 = ci(G["chat", "wm0.02"]), ci(G["long", "wm0.02"]), ci(G["long", "wm0.05"])
dd = ci([a - b for a, b in zip(G["long", "wm0.05"], G["long", "wm0.02"])])
for n, ok, t in (("F1", c2[1] > 0, f"from {c2[1]:+.1f}"), ("F2", l2[1] > 0, f"from {l2[1]:+.1f}"), ("F3", 4 <= l2[0] <= 9, f"{l2[0]:+.1f}%"), ("F4", 6 <= l5[0] <= 12, f"{l5[0]:+.1f}%"),
                 ("F5", dd[1] > 0, f"{dd[0]:+.1f} points, {dd[1]:+.1f} to {dd[2]:+.1f}"), ("F6", max(map(abs, noise)) <= 3, f"at most {max(map(abs, noise)):.1f}%")): print(f"- {n}: {'HELD' if ok else 'MISSED'} ({t})")
