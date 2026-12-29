"""Results page of the limit-and-watermark test. usage: python make_both.py results/both.jsonl > RESULTS-BOTH.md (judge_both.py must have judged the same rows)"""
import contextlib, io, json, re, statistics as st, sys
import judge_both as J
o = io.StringIO()
with contextlib.redirect_stdout(o): J.main(sys.argv[1])
out = o.getvalue()
if "NOT JUDGED" in out: raise SystemExit(out)
C = {}
for l in open(sys.argv[1]):
    r = json.loads(l); C[r["case"], str(r["rep"]), r["setting"]] = r
verdict = dict(x.split() for x in out.strip().split("\n")[-1].split(" | "))
print("# A request limit and the watermark together: timed on the CPU build\n\n96 runs, vLLM 0.36.0, prefix caching on, ordinary server. Plan and predictions, published before any of them: [LIMIT-AND-WATERMARK.md](LIMIT-AND-WATERMARK.md). Judge: judge_both.py.\n\nIN_SHORT\n")
print("| Workload | Setting | Gain over the default | 95% interval (3 sets) | Mean first token | Stops (three sets) |\n|---|---|---|---|---|---|")
for w, q in J.Q.items():
    for s, n in (("default", "default"), (q, f"limit {q[4:]}"), (q + "+wm0.05", f"limit {q[4:]} and 5%"), ("wm0.05", "5%")):
        x = [st.mean(100 * (C[c, str(i), "default"]["seconds"] / C[c, str(i), s]["seconds"] - 1) for i in range(4)) for c in J.SETS[w]]; h = J.T95 * st.stdev(x) / 3 ** .5
        f = st.mean(C[c, str(i), s]["ttft_mean"] for c in J.SETS[w] for i in range(4)); p = ", ".join(str(C[c, "0", s]["stops"]) for c in J.SETS[w])
        print(f"| {'chat' if w == 'chat' else 'long answers'} | {n} | " + ("| " if s == "default" else f"**{st.mean(x):+.1f}%** | {st.mean(x) - h:+.1f} to {st.mean(x) + h:+.1f}%") + f" | {f:.1f} s | {p} |")
print("\n| Comparison | Gain | Three sets | 95% interval |\n|---|---|---|---|")
for l in out.split("\n"):
    if "both over" in l and "default" not in l:
        m = re.fullmatch(r"(\w+): (both over .+? alone) ([+-][\d.]+%), sets (.+), 95% interval (.+)", l)
        print(f"| {m[1]}: {m[2]} | {m[3]} | {m[4]} | {m[5]}% |".replace("%%", "%"))
P = dict(B1="Adding 5% to the limit gains at least 1% on chat and 3% on long answers", B2="Both together are within 1% of 5% alone on both workloads", B3="Both together beat the limit alone in all six sets", B4="Stops, steps and scheduled tokens equal the replay in all 96 runs")
print("\n| | Prediction | Outcome |\n|---|---|---|")
for k, v in P.items(): print(f"| {k} | {v} | {verdict[k].lower()} |")
