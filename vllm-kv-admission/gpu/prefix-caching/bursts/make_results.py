"""Writes RESULTS.md from the timed rows. usage (in this folder): python make_results.py results_bursts.jsonl"""
import json, statistics as st, subprocess, sys
out = subprocess.run([sys.executable, "judge_bursts.py", sys.argv[1]], capture_output=True, text=True); txt = out.stdout + out.stderr
R = {(r["work"], r["seed"], r["setting"], int(r["load"][5:])): r for r in map(json.loads, filter(str.strip, open(sys.argv[1])))}
P = [n for n in (1, 2) if all((w, d, s, n) in R for w in ("chat", "long") for d in range(3) for s in ("default", "wm0.02", "wm0.05"))]
if not P: sys.exit("no complete pass")
L = ["# The bursts with prefix caching on, timed on a T4", "", f"Written by make_results.py from [results_bursts.jsonl](results_bursts.jsonl); {len(P)} complete pass{'es' if len(P) > 1 else ''}, {18 * len(P)} runs. Plan and predictions, dated before the results they judge: [PLAN.md](PLAN.md).", ""]
L += ["| Workload | Setting | Gain, mean of 3 sets | Each pass | Stops per run | Mean first token, s | Median first token, s | Longest pause, mean of runs, s | Largest pause, s |", "|---|---|---|---|---|---|---|---|---|"]
gain = lambda w, s, d, n: 100 * (R[w, d, "default", n]["end"] / R[w, d, s, n]["end"] - 1); G = {}
for w in ("chat", "long"):
    for s, name in (("default", "default"), ("wm0.02", "2%"), ("wm0.05", "5%")):
        x = [R[w, d, s, n] for d in range(3) for n in P]; m = lambda f: st.mean(r[f] for r in x); p = [st.mean(gain(w, s, d, n) for d in range(3)) for n in P]; G[w, s] = st.mean(p)
        L.append(f"| {w} | {name} | " + ("" if s == "default" else f"{G[w, s]:+.1f}%") + " | " + ("" if s == "default" else ", ".join(f"{y:+.1f}" for y in p)) + f" | {m('preemptions_run'):.0f} | {m('ttft_mean'):.1f} | {m('ttft_p50'):.1f} | {m('pause_max'):.1f} | {max(r['pause_max'] for r in x):.1f} |")
if len(P) == 2: L += ["", "**Against the watermark:** on long answers the median first token came later, and on chat 2% made the longest pause longer in all six pairs of runs. In one chat pair (set 0, pass 1) both watermarks lost about 2%; the same default run differed by 4.2% between the passes, more than the chat gain. The plan counts a gain when both pass means are above zero; by the stricter rule that the 95% interval must exclude zero, only long answers gain.", "", "**Reading the rows:** this session's card was 2 to 4% slower than the one of the caching-off runs, so compare gains, not seconds, across the two. `recomputed_pct` also counts tokens found again in the cache; without those the default repeated 21% (long answers) and 6% (chat) of the needed tokens. Asynchronous scheduling was off. Each setting had an engine start of its own."]
F = {0: (134, 137), 1: (107, 110), 2: (129, 132)}; far = {(d, n): max(R["long", d, "default", n]["end"] / F[d][1] - 1, 1 - R["long", d, "default", n]["end"] / F[d][0], 0) for d in F for n in P}
rep = [abs(R[w, d, s, 2]["end"] / R[w, d, s, 1]["end"] - 1) for w in ("chat", "long") for d in range(3) for s in ("default", "wm0.02", "wm0.05")] if len(P) == 2 else []
L += ["", "## Second clock (held_clock.py), long answers", "", f"- Both mean gains between 1.5 and 6%: {'HELD' if all(1.5 <= G['long', s] <= 6 for s in ('wm0.02', 'wm0.05')) else 'FAILED'}" + ("" if len(P) == 2 else " (one pass only)"), f"- Every default run within 5% of its forecast range: {'HELD' if max(far.values()) <= .05 else 'FAILED'} (largest distance {100 * max(far.values()):.1f}%)"]
if rep: L += ["", f"The same run in the two passes, each with an engine start of its own, differed by {100 * st.mean(rep):.1f}% on average and at most {100 * max(rep):.1f}%."]
L += ["", "## Output of judge_bursts.py", "", txt.strip().replace("\n| Burst", "\n\n| Burst"), ""]
open("RESULTS.md", "w").write("\n".join(L)); print("\n".join(L[4:24]))
