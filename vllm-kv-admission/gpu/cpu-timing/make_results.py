"""Write RESULTS.md from results/bursts.jsonl. The verdict lines are the judge's own output, copied whole."""
import contextlib, io, json, os
import judge
os.chdir(os.path.dirname(os.path.abspath(__file__)))
F = "results/bursts.jsonl"
R = [json.loads(l) for l in open(F)]
reps = sorted({str(r["rep"]) for r in R})
b = io.StringIO()
with contextlib.redirect_stdout(b):
    V = judge.main([F], reps)
out = b.getvalue()
head, rest = out.split("\n| Set, repetition", 1)
table, tail = rest.split("\n\n", 1)
machines = sorted({r["machine"]["name"] for r in R})
G = {}
for r in R:
    G.setdefault((r["case"], str(r["rep"])), {})[r["setting"], r["caching"]] = r
by_machine = "## By processor\nPREDICTIONS.md expected one processor type; the jobs landed on more than one. Jobs are compared only within themselves, so the gains stand, but they can be split:\n\n| Processor | Workload | Jobs | Gain, caching off | Gain, caching on |\n|---|---|---|---|---|\n"
for m in machines:
    for w in ("long", "chat"):
        g = [x for (c, _), x in G.items() if c.startswith(w) and x["default", False]["machine"]["name"] == m]
        assert all(len({r["machine"]["name"] for r in x.values()}) == 1 for x in g)
        if g:
            f = lambda on: sum(100 * (x["default", on]["seconds"] / x["wm0.05", on]["seconds"] - 1) for x in g) / len(g)
            by_machine += f"| {m} | {w} | {len(g)} | {f(False):+.1f}% | {f(True):+.1f}% |\n"
words = {None: "not judged", True: "held", False: "**failed**"}
P = {l.split("|")[1].strip(): (l.split("|")[2].strip(), l.split("|")[3].strip()) for l in open("PREDICTIONS.md") if l.startswith("| K")}
open("RESULTS.md", "w").write(f"""# Timed bursts on vLLM's CPU build, prefix caching off and on: results
{len(R)} runs on {', '.join(machines)}, 4 cores, GitHub's shared machines; vLLM {R[0]['vllm']}, Qwen2.5-0.5B-Instruct. Predictions and rules: [PREDICTIONS.md](PREDICTIONS.md), published before any result. One job is one row; its four runs share a machine. These numbers are for this CPU and this small model. They say nothing about the size of the gain on a GPU.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
""" + "".join(f"| {k} | {P[k][0]} | {P[k][1]} | {words[V[k]]} |\n" for k in sorted(P)) + f"""
## Every job
| Set, repetition{table}

{by_machine}
## What the judge printed
```
{head.strip()}

{tail.strip()}
```
Rows: results/bursts.jsonl (with the start time and size of every step). Check: `python judge.py --reps={','.join(reps)} results/bursts.jsonl`
""")
print(open("RESULTS.md").read())
