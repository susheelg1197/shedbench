"""RESULTS.md from the rows. usage: python make_results.py ROWS.jsonl > RESULTS.md"""
import collections, contextlib, io, json, statistics as st, sys
import judge_decode as J
rows = [json.loads(l) for l in open(sys.argv[1])]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    J.main(sys.argv[1])
said = buf.getvalue().strip()
last = said.splitlines()[-1]
if "NOT JUDGED" in last:
    raise SystemExit(said)
V = dict(x.split() for x in last.split(" | "))
C = {(r["case"], str(r["rep"]), r["setting"], r["caching"]): r for r in rows}
gain = lambda c, n, on: 100 * (C[c, n, "default", on]["seconds"] / C[c, n, "wm0.05", on]["seconds"] - 1)
print("# A server that only writes answers: timed on the CPU build\n")
print(f"{len(rows)} runs, vLLM {rows[0]['vllm']}, {rows[0]['machine']['cpus']} cores ({', '.join(sorted({r['machine']['name'] for r in rows}))}). Plan and predictions, published before any of them: [PLAN.md](PLAN.md). One job is one row; its four runs share a machine.\n")
print("| Prefix caching | Workload | 5% watermark, gain | 95% interval (3 sets) | All 12 jobs | Modelled | Ordinary server, same bursts | Mean first token, default to 5% |\n|---|---|---|---|---|---|---|---|")
E = json.load(open("expected.json"))
for on in (False, True):
    for w in J.SETS:
        m = [st.mean(gain(c, str(n), on) for n in range(4)) for c in J.SETS[w]]; h = J.T95 * st.stdev(m) / 3 ** .5
        a = [gain(c, str(n), on) for c in J.SETS[w] for n in range(4)]; t = "on" if on else "off"
        mod = st.mean(100 * (E[c][f"default|{t}|decode"][3] / E[c][f"wm0.05|{t}|decode"][3] - 1) for c in J.SETS[w])
        f = [st.mean(C[c, str(n), s, on]["ttft_mean"] for c in J.SETS[w] for n in range(4)) for s in ("default", "wm0.05")]
        print(f"| {t} | {w} | **{st.mean(m):+.1f}%** | {st.mean(m) - h:+.1f} to {st.mean(m) + h:+.1f}% | {min(a):+.1f} to {max(a):+.1f}% | {mod:+.1f}% | {J.ORDINARY[w, on]:+.1f}% | {f[0]:.0f} to {f[1]:.0f} s |")
P = dict(D1="stops, steps and tokens equal the replay in every run", D2="caching off: at least 20% on chat, 15% on long answers", D3="caching on: at least 5% and 8%",
         D4="larger than on the ordinary server in all four cells", D5="within 3 points of the model in all four cells")
print("\n| | Prediction | Outcome |\n|---|---|---|")
for k, x in P.items(): print(f"| {k} | {x} | {V[k].lower()} |")
print("\n## Every job\n| Set, repetition | Seconds: default off / 5% off / default on / 5% on | Gain off | Gain on |\n|---|---|---|---|")
for w in J.SETS:
    for c in J.SETS[w]:
        for n in map(str, range(4)):
            print(f"| {c}, {n} | {' / '.join(str(round(C[c, n, s, on]['seconds'])) for s, on in J.S)} | {gain(c, n, False):+.1f}% | {gain(c, n, True):+.1f}% |")
print(f"\n## What the judge printed\n```\n{said}\n```\nRows: [results/decode.jsonl](results/decode.jsonl). Check: `python judge_decode.py results/decode.jsonl`")
