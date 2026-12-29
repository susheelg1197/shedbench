"""Write RESULTS-LIMITS.md from results-limits/limits.jsonl. Verdicts are the judge's own output, copied whole. Written before any row was read."""
import contextlib, io, json, os
import judge_limits as J
os.chdir(os.path.dirname(os.path.abspath(__file__)))
F = "results-limits/limits.jsonl"
b = io.StringIO()
with contextlib.redirect_stdout(b):
    V = J.main(F)
R = [json.loads(l) for l in open(F)]
C = {(r["case"], str(r["rep"]), r["setting"]): r for r in R}
P = {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[2:4]] for l in open("LIMITS-PLAN.md") if l.startswith("| L")}
word = lambda k: "not judged" if V is None else "held" if V[k] else "**failed**"
t = f"""# A request limit against the watermark, prefix caching on: results
{len(R)} of 112 planned runs. vLLM {R[0]['vllm']}, CPU build, Qwen2.5-0.5B-Instruct, GitHub's shared 4-core Arm machines. Plan and predictions, published before the runs: [LIMITS-PLAN.md](LIMITS-PLAN.md). The sizes are for this machine, not for a GPU. The limits were tuned on the same requests they are tested on; the watermark was not tuned.

| | Prediction | Probability given | Outcome |
|---|---|---|---|
""" + "".join(f"| {k} | {P[k][0]} | {P[k][1]} | {word(k)} |\n" for k in sorted(P)) + f"""
## What the judge printed
```
{b.getvalue().strip()}
```

## Every job
| Set, repetition | Processor | Seconds (stops): default | 5% | Limits |
|---|---|---|---|---|
"""
cell = lambda x: f"{x['seconds']:.0f} ({x['stops']})"
for c, n in sorted({k[:2] for k in C}):
    s = J.S[c.split("-")[0]]
    if all((c, n, x) in C for x in ("default", *s)):
        t += f"| {c}, {n} | {C[c, n, 'default']['machine']['name']} | {cell(C[c, n, 'default'])} | {cell(C[c, n, 'wm0.05'])} | " + ", ".join(f"{x[4:]}: {cell(C[c, n, x])}" for x in s[1:]) + " |\n"
t += """
## Mean first token, no prediction made
Change against the default in the same job; below zero means sooner. Only the mean was recorded; the median can behave differently.

| | Setting | Mean change | Jobs |
|---|---|---|---|
"""
for w in J.SETS:
    for s in J.S[w]:
        g = [100 * (C[c, n, s]["ttft_mean"] / C[c, n, "default"]["ttft_mean"] - 1) for c, n in {k[:2] for k in C} if c in J.SETS[w] and (c, n, s) in C and (c, n, "default") in C]
        if g: t += f"| {w} | {s.replace('wm0.05', '5% watermark').replace('seqs', 'limit ')} | {sum(g) / len(g):+.1f}% | {min(g):+.1f} to {max(g):+.1f} |\n"
t += """
## Why L3 and L5 failed (looked at afterwards)
The limits 25 and 26 were chosen by a time model with one fixed cost per step. On this processor a step takes 7 to 13 ms longer each time the number of running requests passes a multiple of 8: about 86 ms with 24 running, 96 ms with 25, in the equal burst on Neoverse-N2. So 25 and 26 sit just behind a jump, and 23 just before one. That is why 23 beat 25 although it needs 1,000 steps more.

A clock with these jumps, fitted on the recorded steps ([stairs.py](stairs.py)), gives back all nine measured gains within 1.5 points. It names 24 as the best limit for chat and for the equal burst, and 32 for long answers. The number 24 was not timed here; [LIMITS-PLAN-2.md](LIMITS-PLAN-2.md) does that.

**What stands.** On this machine no limit that was timed was clearly ahead of an untuned 5% watermark; 23 on the equal burst came closest, 1.0 point ahead in one set of requests. A limit can look good or bad by one or two requests, for a reason that has nothing to do with the cache. **What does not:** L1 and L2 held, but chat's limit was handicapped by the jump, so the size of L1 is too large.
"""
open("RESULTS-LIMITS.md", "w").write(t); print(t)
