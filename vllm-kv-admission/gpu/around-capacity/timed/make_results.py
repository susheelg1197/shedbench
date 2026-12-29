"""Writes RESULTS.md and rows.jsonl (without the step logs). usage: make_results.py RAW.jsonl. Verdicts are the judge's own output, copied whole. Written before any row was read."""
import json, os, subprocess, sys
raw = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(os.path.abspath(__file__)))
R = [json.loads(l) for l in open(raw)]
for r in R: r.pop("step_log", None)
with open("rows.jsonl", "w") as f: f.writelines(json.dumps(r) + "\n" for r in R)
j = subprocess.run([sys.executable, "judge.py", "rows.jsonl"], capture_output=True, text=True); out = (j.stdout + j.stderr).strip()
V = {l[:2]: l.split()[1] for l in out.split("\n") if l[:1] == "C" and l[1:2].isdigit()}
P = [[c.strip() for c in l.split("|")[1:4]] for l in open("PLAN.md") if l.startswith("| C")]
t = f"""# A 2% watermark with requests that keep arriving, timed: results
{len(R)} of 96 planned runs. vLLM {R[0].get('vllm', 'version not recorded')}, CPU build, Qwen2.5-0.5B-Instruct, prefix caching on, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [PLAN.md](PLAN.md). The sizes are for this machine, not for a GPU, and this test cannot show a cost near capacity.

| | Prediction | Confidence | Outcome |
|---|---|---|---|
""" + "".join(f"| {k} | {p} | {c} | {dict(held='held', FAILED='**failed**').get(V.get(k), 'not judged')} |\n" for k, p, c in P) + f"""
## What the judge printed
Changes are against the mean of the default's two runs in the same job, with 95% intervals over 12 request sets.
```
{out}
```

Rebuild: `python make_results.py rows.jsonl`
"""
open("RESULTS.md", "w").write(t); print(t)
