"""Judge R1-R5 of PREDICTIONS.md. Usage: python judge.py [output.txt]"""
import csv, re, sys
sim, on, sig, key = {}, False, None, None
for l in open("simulated.txt"):
    if l.startswith("=="): on = "arrivals" in l
    elif l.startswith("lognormal"): sig = float(re.search(r"sigma ([\d.]+)", l)[1])
    elif "fed the" in l:
        m = re.search(r"fed the (\w+), tolerance ([\d.]+), cap (\d+)", l); key = ({"minimum": "min"}.get(m[1], m[1]), float(m[2]), int(m[3]))
    elif on:
        m = re.search(r"^\s+(.+?)\s+rejected\s+([\d.]+)%.*?work\s+([\d.]+)%\s+median\s+(\d+) ms\s+p99\s+(\d+) ms\s+limit\s+(\d+)", l)
        sim[sig, *key, m[1]] = dict(rej=float(m[2]), work=float(m[3]), p50=float(m[4]))
run = {}
for r in csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "output.txt")):
    if float(r["max_client_lag_ms"]) > 200 or int(r["errors"]): print("NOT COUNTED:", r)
    run[float(r["dist"][2:]), r["feed"], float(r["tol"]), int(r["cap"]), r["phase"], int(r["seed"])] = dict(rej=float(r["rejected_pct"]), work=float(r["work_pct"]), p50=float(r["p50_ms"]), lim=float(r["mean_limit"]))
print("| Sigma | Fed, tolerance, cap | Phase | Rejected %: server (simulated) | Useful work % | Median ms |\n|---|---|---|---|---|---|")
for s, f, t, c in sorted({k[:4] for k in run}):
    for p in ("before", "30 s-2 min", "2-10 min", "10-20 min", "after 2-5 min"):
        x = [run[k] for k in sorted(run) if k[:5] == (s, f, t, c, p)]; m = sim[s, f, t, c, p]
        print(f"| {s} | {f}, {t}, {c} | {p} | " + " | ".join(f"{', '.join(format(y[v], '.1f') for y in x)} ({m[v]:g})" for v in ("rej", "work", "p50")) + " |")
over = ("30 s-2 min", "2-10 min", "10-20 min")
over_after = over + ("after 0-2 min", "after 2-5 min")
mean = [k for k in run if k[1] == "mean"]
def say(n, bad): print(f"{n}: {'HELD' if not bad else 'MISSED ' + str(bad)}")
say("R1", [(k, run[k]["rej"], sim[k[:5]]["rej"]) for k in mean if k[4] in over_after and abs(run[k]["rej"] - sim[k[:5]]["rej"]) > 2])
say("R2", [(k, run[k]["work"]) for k in mean if k[4] in over and run[k]["work"] < 99])
say("R3", [(k, run[k]["p50"], sim[k[:5]]["p50"]) for k in mean if k[4] == "10-20 min" and abs(run[k]["p50"] / sim[k[:5]]["p50"] - 1) > .15])
say("R4", [(k, run[k]["work"]) for k in run if k[0] == 1 and k[1] == "min" and k[4] in ("0-30 s",) + over and run[k]["work"] >= 40])
say("R5", [(k, run[k]["p50"]) for k in run if k[2:5] == (1.5, 1000, "10-20 min") and run[k]["p50"] <= 3 * {.5: 71, 1: 49}[k[0]]])
print(len({k[:4] + k[5:] for k in run}), "of 16 runs")
