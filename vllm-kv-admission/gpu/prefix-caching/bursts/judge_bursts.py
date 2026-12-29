"""Judges B1-B5 of PLAN.md. usage (in this folder): python judge_bursts.py results_bursts.jsonl"""
import json, statistics as st, sys
C = {(c["work"], c["seed"]): c for c in json.load(open("cases.json"))}; S = ("default", "wm0.02", "wm0.05"); T = {}; bad = []
for r in map(json.loads, filter(str.strip, open(sys.argv[1]))):
    k = (r["work"], r["seed"], r["setting"], int(r["load"][5:]))
    if r["phase"] != "bursts" or k in T: continue
    e = C[k[:2]]["expected"][r["setting"]]; got = [r["preemptions_run"], r["steps_run"], r["scheduled_tokens_run"]]
    if not r["lengths_ok"] or not r["ledger_ok"] or r["preemptions_run"] != r["preemptions_vllm_metric"] or "T4" not in r["env"]["gpu"] or not r["env"]["running_settings"]["prefix_caching"] or r["completed"] != 128: print("NOT USED", k); continue
    if got != e: bad.append((k, got, e))
    T[k] = r["end"]
P = [n for n in (1, 2) if all((w, d, s, n) in T for w, d in C for s in S)]; print("complete passes:", P, "| runs:", len(T), "| differ from the replay:", bad or "none")
if not P: sys.exit("no complete pass, nothing judged")
print("\n| Burst | Pass | Seconds: default | 2% | 5% | Gain 2% | Gain 5% | By the recorded steps: 2% | 5% |\n|---|---|---|---|---|---|---|---|---|"); G = {}
g = lambda a, b: 100 * (a / b - 1)
for w, d in C:
    m = C[w, d]["modelled_seconds"]
    for n in P:
        t = [T[w, d, s, n] for s in S]
        for s, x in zip(S[1:], t[1:]): G.setdefault((w, s, d), []).append(g(t[0], x))
        print(f"| {w}-{d} | {n} | " + " | ".join(f"{x:.1f}" for x in t) + f" | {g(t[0], t[1]):+.1f}% | {g(t[0], t[2]):+.1f}% | {g(m['default'], m['wm0.02']):+.1f}% | {g(m['default'], m['wm0.05']):+.1f}% |")
M = {}
for w in ("chat", "long"):
    for s in S[1:]:
        x = [st.mean(G[w, s, d]) for d in range(3)]; M[w, s] = st.mean(x); h = 4.303 * st.stdev(x) / 3 ** .5
        print(f"{w} {s}: mean {M[w, s]:+.1f}%, sets {', '.join(f'{y:+.1f}' for y in x)}, 95% interval {M[w, s] - h:+.1f} to {M[w, s] + h:+.1f}")
if bad: sys.exit("B5 FAILED: nothing else is judged before the cause is known")
sign = lambda w, s: [st.mean(G[w, s, d][k] for d in range(3)) for k in range(len(P))]
for w in ("chat", "long"):
    for s in S[1:]:
        x = sign(w, s); print(f"{w} {s}: mean of each pass {', '.join(f'{y:+.1f}' for y in x)}:", "one pass only, UNDECIDED" if len(x) < 2 else "GAINS in both passes" if min(x) > 0 else "DOES NOT GAIN in either pass" if max(x) <= 0 else "UNDECIDED, the passes disagree")
V = {"B1": -.5 <= M["chat", "wm0.05"] <= 2.5, "B2": .5 <= M["long", "wm0.05"] <= 4.5, "B3": M["chat", "wm0.02"] > M["chat", "wm0.05"], "B4": 0 < M["chat", "wm0.02"] <= 4, "B5": True}
print(" | ".join(f"{k} {'HELD' if v else 'FAILED'}" for k, v in V.items()))
