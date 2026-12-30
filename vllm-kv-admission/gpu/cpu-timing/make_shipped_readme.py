"""python3 make_shipped_readme.py RUN_ID [FOLDER]: writes FOLDER/README.md (results-shipped) from judged.txt; wording follows SHIPPED-PLAN.md's rules."""
import pathlib, re, subprocess, sys
D = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).parent / "results-shipped"); J = (D / "judged.txt").read_text()
table = J[J.index("| Workload"):J.index("\nThe same default run")].strip(); noise = re.search(r"The same default run twice.*", J)[0]
F = {n: (v, t) for n, v, t in re.findall(r"^- (F\d): (HELD|MISSED) \((.*)\)$", J, re.M)}; assert len(F) == 6, F
P = {"F1": "Chat, 2%: the interval lies above zero", "F2": "Long answers, 2%: the interval lies above zero", "F3": "Long answers, 2%: mean gain between 4 and 9%", "F4": "Long answers, 5%: mean gain between 6 and 12%", "F5": "Long answers: 5% gains more than 2%, interval above zero", "F6": "The same default run twice differs by at most 3% in all 16 sets"}
C = dict(F1="80%", F2="95%", F3="80%", F4="80%", F5="70%", F6="65%"); held = sum(v == "HELD" for v, _ in F.values())
say = [f"- {w}: a gain from a 2% watermark " + ("was found at these settings." if F[n][0] == "HELD" else "**was not found** at these settings: the interval includes zero or lies below it.") for n, w in (("F1", "Chat"), ("F2", "Long answers"))]
say.append("- Long answers: 5% was better than 2% here. The general advice stays 0.02, with 0.05 if requests are still being stopped." if F["F5"][0] == "HELD" else "- Long answers: 5% was not shown to be better than 2%.")
import json, statistics as st
W = {w: [(r["setting"], r["window"]) for r in map(json.loads, open(D / "shipped.jsonl")) if r["case"].split("-")[1] == w] for w in ("chat", "long")}
off = {w: st.mean(x["offered_tok_per_s"] / x["tok_per_s"] for s, x in W[w] if s.startswith("default")) for w in W}
rec = lambda w, s: st.mean(x["recomputed_pct"] for q, x in W[w] if q.startswith(s))
load = f"In the measured window the arriving requests asked for {off['chat']:.2f} times (chat) and {off['long']:.2f} times (long answers) the tokens the default server produced, so the queue grew in every setting. Recomputed tokens, as a share of the needed work: {rec('chat', 'default'):.0f}% by default, {rec('chat', 'wm0.02'):.0f}% with 2% and {rec('chat', 'wm0.05'):.0f}% with 5% on chat; {rec('long', 'default'):.0f}, {rec('long', 'wm0.02'):.0f} and {rec('long', 'wm0.05'):.0f}% on long answers."
now = subprocess.check_output(["date", "+%Y-%m-%d %H:%M"], text=True).strip()
(D / "README.md").write_text(f"""# A watermark at the settings `vllm serve` uses on a CPU, timed over eight request sets per workload

{now}. [Plan and predictions](../SHIPPED-PLAN.md), published before the runs: {held} of 6 held. Run {sys.argv[1]}, 64 runs on GitHub's 4-core Arm machines, vLLM 0.36.0, Qwen2.5-0.5B-Instruct, the arrival times of our GPU runs at 1.4 times capacity, stretched for this slower machine (3.0 times for chat, 2.8 for long answers). Blocks of 128 tokens, 2,048 tokens per step, at most 128 running requests, prefix caching on. The cache of 32,768 tokens is our choice, to create the shortage a larger model meets. Gains are against the mean of two default runs on the same machine.

{table}

{noise} {load}

{chr(10).join(say)}

| | Prediction | Confidence | Result | |
|---|---|---|---|---|
""" + "\n".join(f"| {n} | {P[n]} | {C[n]} | {F[n][1]} | {'held' if F[n][0] == 'HELD' else '**missed**'} |" for n in P) + """

**What this does not show.** A small model on a small CPU server, and two kinds of traffic. The size of a gain does not carry over to a GPU. The sets of each workload are windows of one trace; the second and third chat sets share about three quarters of their requests.

[Rows](shipped.jsonl), [judge's output](judged.txt), [packages](packages.txt). Rebuild: `python ../judge_shipped.py shipped.jsonl`.
""")
