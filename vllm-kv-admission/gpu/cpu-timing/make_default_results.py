"""Write RESULTS-DEFAULT.md from results-default/default.jsonl. Verdicts are the judge's own output, copied whole. Written before any row was read."""
import contextlib, io, json, os
import judge_default as J
os.chdir(os.path.dirname(os.path.abspath(__file__)))
F = "results-default/default.jsonl"
b = io.StringIO()
with contextlib.redirect_stdout(b):
    V = J.main(F)
R = [json.loads(l) for l in open(F)]
C = {(r["case"], str(r["rep"]), r["setting"]): r for r in R}
P = {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[2:4]] for l in open("DEFAULT-PLAN.md") if l.startswith("| M")}
word = lambda k: "not judged" if V is None else "held" if V[k] else "**failed**"
t = f"""# A 2% watermark with prefix caching on: results
{len(R)} of 96 planned runs. vLLM {R[0]['vllm']}, CPU build, Qwen2.5-0.5B-Instruct, bursts of 128 requests, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [DEFAULT-PLAN.md](DEFAULT-PLAN.md). The sizes are for this machine, not for a GPU, and this test cannot show harm to traffic that is rarely stopped.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
""" + "".join(f"| {k} | {P[k][0]} | {P[k][1]} | {word(k)} |\n" for k in sorted(P)) + f"""
## What the judge printed
```
{b.getvalue().strip()}
```

## Every job
| Set, repetition | Processor | Seconds: default / default again | 2% | 5% | Stops: default, 2%, 5% |
|---|---|---|---|---|---|
"""
for c, n in sorted({k[:2] for k in C}):
    x = {s: C.get((c, n, s)) for s in J.S}
    if all(x.values()):
        s = {k: f"{v['seconds']:.0f}" for k, v in x.items()}
        t += f"| {c}, {n} | {x['default']['machine']['name']} | {s['default']} / {s['default-again']} | {s['wm0.02']} | {s['wm0.05']} | {x['default']['stops']}, {x['wm0.02']['stops']}, {x['wm0.05']['stops']} |\n"
G = lambda w, s: [100 * (C[c, n, s]["ttft_mean"] / C[c, n, "default"]["ttft_mean"] - 1) for c, n in {k[:2] for k in C} if c.startswith(w)]
t += """
## Looked at afterwards: the mean first token
No prediction was made for this. Only the mean was recorded in the bursts; the median can behave differently.

| | Default again | 2% | 5% |
|---|---|---|---|
"""
for w in ("chat", "long"):
    t += f"| {w} | " + " | ".join(f"{sum(g)/len(g):+.1f}% ({min(g):+.1f} to {max(g):+.1f})" for g in (G(w, s) for s in ("default-again", "wm0.02", "wm0.05"))) + " |\n"
t += "\nBelow zero means sooner. Change of the mean first token against the default in the same job, 12 jobs each.\n"
open("RESULTS-DEFAULT.md", "w").write(t); print(t)
