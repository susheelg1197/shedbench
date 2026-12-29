"""Judges C1-C7. usage: judge.py ROWS.jsonl"""
import json, math, statistics as st, sys
SETS = dict(chat=range(100, 112), long=range(10, 22)); S = ("default", "wm0.02", "default-again", "wm0.05"); T = 2.201      # 95%, 11 degrees of freedom
C = {}
for l in open(sys.argv[1]):
    r = json.loads(l); _, w, d = r["case"].split("-"); k = w, int(d), r["setting"]
    if k in C: raise SystemExit(f"two rows for {k}: decide by hand which counts, and say so")
    assert r["caching"] and r["load"] == "1.2" and k[1] in SETS[w] and k[2] in S, k
    C[k] = r
want = [(w, d, s) for w in SETS for d in SETS[w] for s in S]; missing = [k for k in want if k not in C]
bad = [k for k in C if not (C[k]["lengths_ok"] and C[k]["ledger_ok"])]
two = [(w, d) for w in SETS for d in SETS[w] if len({C[w, d, s]["machine"]["name"] for s in S if (w, d, s) in C}) > 1]
print(f"{len(want)} runs planned, {len(want) - len(missing)} there; missing {missing or 'none'}; wrong lengths or token counts {bad or 'none'}; on two processors {two or 'none'}")
if missing or bad or two: raise SystemExit("NOT JUDGED")
W = lambda w, d, s, f: C[w, d, s]["window"][f]
base = lambda w, d, f: (W(w, d, "default", f) + W(w, d, "default-again", f)) / 2       # the default is the mean of its two runs in the job
def ci(x): m = st.mean(x); h = T * st.stdev(x) / math.sqrt(len(x)); return m, m - h, m + h
G = {}; F = {}; N = {}
for w in SETS:
    N[w] = ci([100 * (W(w, d, "default-again", "tok_per_s") / W(w, d, "default", "tok_per_s") - 1) for d in SETS[w]])
    print(f"{w}: the default against itself {N[w][0]:+.1f}% ({N[w][1]:+.1f} to {N[w][2]:+.1f}); default {st.mean(base(w, d, 'tok_per_s') for d in SETS[w]):.1f} tokens/s, first token mean {st.mean(base(w, d, 'ttft_mean') for d in SETS[w]):.1f} s, median {st.mean(base(w, d, 'ttft_p50') for d in SETS[w]):.1f} s, stops {st.mean(base(w, d, 'preemptions') for d in SETS[w]):.1f}")
    for s in ("wm0.02", "wm0.05"):
        x = [100 * (W(w, d, s, "tok_per_s") / base(w, d, "tok_per_s") - 1) for d in SETS[w]]; G[w, s] = ci(x)
        f = {k: [W(w, d, s, k) - base(w, d, k) for d in SETS[w]] for k in ("ttft_mean", "ttft_p50", "ttft_p99", "pause_max")}; F[w, s] = st.mean(f["ttft_mean"])
        print(f"  {s}: tokens/s {G[w, s][0]:+.1f}% ({G[w, s][1]:+.1f} to {G[w, s][2]:+.1f}), sets {', '.join(f'{v:+.1f}' for v in x)}, above zero {sum(v > 0 for v in x)} of 12; first token mean {F[w, s]:+.1f} s, later in {sum(v > 0 for v in f['ttft_mean'])}; median {st.mean(f['ttft_p50']):+.1f} s, later in {sum(v > 0 for v in f['ttft_p50'])}; p99 {st.mean(f['ttft_p99']):+.1f} s; longest pause {st.mean(f['pause_max']):+.1f} s; stops {st.mean(W(w, d, s, 'preemptions') for d in SETS[w]):.1f}")
def say(k, ok, v): print(f"{k} {'held  ' if ok else 'FAILED'} {v}")
r = lambda x: round(x, 2)
say("C1", 2 <= G["long", "wm0.02"][0] <= 8, r(G["long", "wm0.02"][0])); say("C2", G["long", "wm0.02"][1] > 0, r(G["long", "wm0.02"][1]))
say("C3", G["chat", "wm0.02"][0] >= 1, r(G["chat", "wm0.02"][0])); say("C4", G["chat", "wm0.02"][1] > 0, r(G["chat", "wm0.02"][1]))
x = [r(G[w, "wm0.02"][0] - G[w, "wm0.05"][0]) for w in SETS]; say("C5", max(map(abs, x)) <= 2, x)
x = [r(F[w, "wm0.02"]) for w in SETS]; say("C6", max(x) < 0, x); x = [r(N[w][0]) for w in SETS]; say("C7", max(map(abs, x)) <= 1.5, x)
