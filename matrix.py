#!/usr/bin/env python3
"""Run every strategy through every scenario several times.

    python3 matrix.py --repeats 10 --parallel 4 --out results/main

Writes summary.csv (one row per run), timeline.csv (one row per second per
run) and limits.csv (the strategy's limit, sampled ten times a second).
Standard library only.
"""
import argparse, json, os, random, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD = {
    "S": "scenario,guard,repeat,offered,good,rejected,late,attempts,p50_ms,p99_ms,bound_good,mean_service_ms,max_sched_lag_ms,errors",
    "T": "scenario,guard,repeat,second,offered,good,rejected,late,attempts,p50_ms,p99_ms",
    "L": "scenario,guard,repeat,ms,limit,in_guard,waiting",
}

def one(job, extra):
    scen, guard, rep, spec = job
    cmd = [os.path.join(HERE, "shedbench"), "run", "-guard", guard, "-scenario", scen,
           "-repeat", str(rep), "-phases", spec["phases"], "-retries", str(spec["retries"])] + extra
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(f"FAILED {scen} {guard} #{rep}: {p.stderr[-300:]}\n")
    return p.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--out", default="results/main")
    ap.add_argument("--scenarios", default="")
    ap.add_argument("--guards", default="")
    ap.add_argument("--extra", default="", help="extra flags passed to every run")
    a = ap.parse_args()

    scen = json.load(open(os.path.join(HERE, "scenarios.json")))
    if a.scenarios:
        scen = {k: scen[k] for k in a.scenarios.split(",")}
    else:
        for k in ("brownout-long", "steady"):  # only run when asked for
            scen.pop(k, None)
    guards = a.guards.split(",") if a.guards else subprocess.run(
        [os.path.join(HERE, "shedbench"), "guards"], capture_output=True, text=True).stdout.split()
    jobs = [(s, g, r, spec) for s, spec in scen.items() for g in guards for r in range(1, a.repeats + 1)]
    random.Random(1).shuffle(jobs)  # so drift on the machine is not confounded with strategy
    os.makedirs(a.out, exist_ok=True)
    files = {k: open(os.path.join(a.out, n), "w") for k, n in
             (("S", "summary.csv"), ("T", "timeline.csv"), ("L", "limits.csv"))}
    for k, f in files.items():
        f.write(HEAD[k] + "\n")
    t0, done = time.time(), 0
    with ThreadPoolExecutor(a.parallel) as ex:
        for out in ex.map(lambda j: one(j, a.extra.split()), jobs):
            for line in out.splitlines():
                if line[:2] in ("S,", "T,", "L,"):
                    files[line[0]].write(line[2:] + "\n")
            done += 1
            if done % 20 == 0 or done == len(jobs):
                print(f"{done}/{len(jobs)} runs, {time.time()-t0:.0f}s", flush=True)
    for f in files.values():
        f.close()

if __name__ == "__main__":
    main()
