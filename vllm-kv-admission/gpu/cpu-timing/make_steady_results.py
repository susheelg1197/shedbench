"""Steady rows + prediction -> results page. usage: python make_steady_results.py ROWS PREDICTED OUT. Written before any steady row was read."""
import contextlib, io, json, sys
import judge_steady
rows, pred, out = sys.argv[1:]
R = [json.loads(l) for l in open(rows)]
P = {(p["work"], p["seed"], p["setting"], p["caching"]): p["tok_per_s"] for p in json.load(open(pred))}
C = {}
for r in R:
    k = r["case"], str(r["rep"]), r["setting"], r["caching"]
    assert k not in C, f"two rows for {k}"
    assert k[0] in {f"steady-{w}-{d}" for w in ("chat", "long") for d in range(3)} and k[1] in "0123" and k[2] in ("default", "wm0.05"), f"not planned: {k}"
    C[k] = r
ok = lambda r: r["lengths_ok"] and r["ledger_ok"]
def gains(w, on, machine=None):
    g = []
    for d in range(3):
        for n in range(4):
            a, b = (C.get((f"steady-{w}-{d}", str(n), s, on)) for s in ("default", "wm0.05"))
            if a and b and ok(a) and ok(b) and machine in (None, a["machine"]["name"]):
                assert a["machine"]["name"] == b["machine"]["name"]
                g.append(100 * (b["window"]["tok_per_s"] / a["window"]["tok_per_s"] - 1))
    return g
mean = lambda x: sum(x) / len(x) if x else None
def predicted(w, on):
    return mean([100 * (P[w, d, "wm0.05", on] / P[w, d, "default", on] - 1) for d in range(3)])
f = lambda x: "none" if x is None else f"{x:+.1f}%"
G = {(w, on): gains(w, on) for w in ("chat", "long") for on in (False, True)}
full = {k: len(v) == 12 for k, v in G.items()}
m = {k: mean(v) for k, v in G.items()}
L = {
 "L1": m["chat", True] and 2 <= m["chat", True] <= 10 if full["chat", True] else None,
 "L2": True if sum(x > 0 for x in G["chat", True]) >= 9 else False if sum(x <= 0 for x in G["chat", True]) > 3 else None,
 "L3": m["chat", True] < m["chat", False] if full["chat", True] and full["chat", False] else None,
 "L4": 5 <= m["long", True] <= 15 if full["long", True] else None,
 "L5": False if any(full[k] and abs(m[k] - predicted(*k)) > 3 for k in G) else True if all(full.values()) else None}
T = {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[2:4]] for l in open("STEADY-PREDICTED.md") if l.startswith("| L")}
sets = lambda x, w: ", ".join(sorted({r["case"][-1] for r in R if r["machine"]["name"] == x and r["case"].startswith(f"steady-{w}")}))
word = {None: "not judged: pairs missing", True: "held", False: "**failed**"}
W = lambda w, s, on, key: mean([r["window"][key] for (c, _, x, o), r in C.items() if c.startswith(f"steady-{w}") and (x, o) == (s, on) and ok(r)])
t = f"""# Steady overload on vLLM's CPU build, prefix caching off and on: results
{len(R)} of 96 planned runs. vLLM {R[0]['vllm']}, Qwen2.5-0.5B-Instruct, 4 Arm cores, GitHub's shared machines. Plan and consequences: [STEADY-PLAN.md](STEADY-PLAN.md). Prediction, published before the runs: [STEADY-PREDICTED.md](STEADY-PREDICTED.md). The sizes are for this machine, not for a GPU.

| Workload | Caching | Pairs | Mean gain of the 5% watermark | Lowest to highest | Above zero | Replay had predicted |
|---|---|---|---|---|---|---|
"""
for (w, on), g in G.items():
    t += f"| {w} | {'on' if on else 'off'} | {len(g)} | {f(mean(g))} | " + (f"{min(g):+.1f} to {max(g):+.1f}%" if g else "") + f" | {sum(x > 0 for x in g)} of {len(g)} | {f(predicted(w, on))} |\n"
t += "\n**Read with care.** The 12 pairs per row are four repetitions of three request sets, not 12 independent samples; chat sets 1 and 2 also share 82 requests. Load means 1.4 times what the default carries with caching off. With caching on the default carries more, so there the overload is milder: about 1.25 to 1.32 times on chat by the replay. With caching on, the token check only bounds the count: it accepts anything from no to full repetition of dropped tokens.\n"
t += "\n| | Prediction | Probability given | Outcome |\n|---|---|---|---|\n" + "".join(f"| {k} | {T[k][0]} | {T[k][1]} | {word[L[k]]} |\n" for k in L)
t += "\n## What each setting did, means\n| Workload | Caching | Setting | Tokens/s | Tokens dropped at stops | Stops | Median first token |\n|---|---|---|---|---|---|---|\n"
for w in ("chat", "long"):
    for on in (False, True):
        for s in ("default", "wm0.05"):
            v = [W(w, s, on, k) for k in ("tok_per_s", "recomputed_tokens", "preemptions", "ttft_p50")]
            if v[0]: t += f"| {w} | {'on' if on else 'off'} | {s} | {v[0]:.1f} | {v[1]:,.0f} | {v[2]:.0f} | {v[3]:.0f} s |\n"
t += "\nDropped tokens must be computed again with caching off. With caching on some are found again, so `recomputed_tokens` and `recomputed_pct` in the rows and in steady_predicted.json overstate the repeated work there.\n"
t += "\n## By processor\nThe processors did not all run the same sets, so a difference between them may come from the sets.\n\n| Processor | Workload | Sets | Pairs, off and on | Caching off | Caching on |\n|---|---|---|---|---|---|\n"
for x in sorted({r["machine"]["name"] for r in R}):
    for w in ("chat", "long"):
        a, b = gains(w, False, x), gains(w, True, x)
        if a or b: t += f"| {x} | {w} | {sets(x, w)} | {len(a)}, {len(b)} | {f(mean(a))} | {f(mean(b))} |\n"
for w in ("chat", "long"):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): judge_steady.main(rows, pred, w)
    t += f"\n## The judge on {w}\n```\n{b.getvalue().strip()}\n```\n"
open(out, "w").write(t); print(t)
