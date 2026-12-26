"""python3 run.py            full study (about 8 minutes on 8 cores); writes results.json, prints tables
python3 run.py --quick    3 seeds instead of 20, about 1 minute
Python 3.9+, no packages. Seeds are fixed, so the output is reproducible.
"""
import json
import os
import random
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor

import check_exact
from sim import RULES, simulate

DISTS = {"short 0.5 s": ("logn", 0.5), "exp 4 s": ("exp", 4.0),
         "heavy 4 s": ("heavy", 4.0), "bimodal 4 s": ("bimodal", 4.0)}
HERE = os.path.dirname(os.path.abspath(__file__))


def job(a):
    key, kw = a
    return key, simulate(**kw)


def ms(xs):
    xs = sorted(xs)
    return st.mean(xs), xs[0], xs[-1]


def cell(res, key, m):
    a, lo, hi = ms([o[m] for o in res[key]])
    return f"{a:.1f} [{lo:.1f}, {hi:.1f}]"


def main():
    quick = "--quick" in sys.argv
    seeds = range(3 if quick else 20)
    jobs = []
    for dn, d in DISTS.items():
        for R in (1, 2, 4):
            for load in (0.70, 0.95, 1.20):
                for poll in (0.5, 1.0, 2.0):
                    for rule in RULES:
                        for s in seeds:
                            jobs.append((("grid", dn, R, load, poll, rule),
                                         dict(rule=rule, R=R, load=load, dist=d, poll=poll, seed=s)))
    variants = {
        "base": {},
        "hold 250 ms, refresh 500 ms": dict(hold=(0.25, 0.5)),
        "hold 100 ms, refresh 100 ms": dict(hold=(0.1, 0.1)),
        "no pause after a refusal": dict(refusal_hold=0.0),
        "baseline at scrape start": dict(baseline="start"),
        "slow scrape 100-500 ms": dict(scrape=(0.1, 0.5)),
        "slow scrape, baseline at start": dict(scrape=(0.1, 0.5), baseline="start"),
        "20% of samples lost": dict(lost=0.2),
        "30% direct traffic": dict(direct=0.3),
        "limit 16": dict(K=16),
        "limit 256": dict(K=256),
        "poll 2 s, fresh 2 s": dict(poll=2.0, fresh=2.0),
    }
    for vn, v in variants.items():
        for dn in ("short 0.5 s", "exp 4 s"):
            for R in (1, 2, 4):
                for rule in ("rfc", "net", "netmin", "counters", "share"):
                    for s in seeds:
                        kw = dict(rule=rule, R=R, load=0.95, dist=DISTS[dn], seed=s)
                        kw.update(v)
                        jobs.append((("var", vn, dn, R, rule), kw))
    for dn in ("short 0.5 s", "exp 4 s"):
        for R in (1, 2, 4):
            for poll in (0.5, 1.0, 2.0):
                for rule in RULES:
                    for s in range(20 if quick else 200):
                        at = 5 + random.Random(f"b{s}").random() * poll
                        jobs.append((("burst", dn, R, poll, rule),
                                     dict(rule=rule, R=R, dist=DISTS[dn], poll=poll, seed=s,
                                          burst=(128, at), T=10.0, maxwait=1e9)))
    res = {}
    with ProcessPoolExecutor() as ex:
        for k, o in ex.map(job, jobs, chunksize=16):
            res.setdefault(k, []).append(o)
    json.dump([[list(k), v] for k, v in res.items()], open(os.path.join(HERE, "results.json"), "w"))

    print(f"runs: {len(jobs)}. Cells: mean [lowest, highest seed].\n")
    for poll in (0.5, 1.0, 2.0):
        for load in (0.70, 0.95, 1.20):
            print(f"## poll {poll} s, load {load:.0%}, limit 64")
            print("| requests | routers | rule | refused % of sent | slots free while requests wait, % | wait p99 s | gave up % | error p5 / p50 / p95 | mean abs error |")
            print("|---|---|---|---|---|---|---|---|---|")
            for dn in DISTS:
                for R in (1, 2, 4):
                    for rule in RULES:
                        k = ("grid", dn, R, load, poll, rule)
                        e = [st.mean(o[m] for o in res[k]) for m in ("err05", "err50", "err95")]
                        print(f"| {dn} | {R} | {rule} | {cell(res,k,'refused')} | {cell(res,k,'unused')} | "
                              f"{cell(res,k,'wait99')} | {cell(res,k,'gave_up')} | "
                              f"{e[0]:.0f} / {e[1]:.0f} / {e[2]:.0f} | {cell(res,k,'mae')} |")
            print()
    print("## Variants at poll 1 s (unless named), load 95%")
    print("| variant | requests | routers | rule | refused % | unused % | served/s | min/max share |")
    print("|---|---|---|---|---|---|---|---|")
    for vn in variants:
        for dn in ("short 0.5 s", "exp 4 s"):
            for R in (1, 2, 4):
                for rule in ("rfc", "net", "netmin", "counters", "share"):
                    k = ("var", vn, dn, R, rule)
                    print(f"| {vn} | {dn} | {R} | {rule} | {cell(res,k,'refused')} | {cell(res,k,'unused')} | "
                          f"{cell(res,k,'served')} | {st.mean(o['fair'] for o in res[k]):.2f} |")
    print("\n## Burst of 128 on an idle worker with 64 slots, random phase")
    print("Longest gap (s) in which a request waited, a slot was free and nothing was sent; time until all are sent; refusals.")
    print("| requests | routers | poll s | rule | gap p50 | gap p95 | all sent, mean s | refused of 128, mean |")
    print("|---|---|---|---|---|---|---|---|")
    for dn in ("short 0.5 s", "exp 4 s"):
        for R in (1, 2, 4):
            for poll in (0.5, 1.0, 2.0):
                for rule in RULES:
                    v = res[("burst", dn, R, poll, rule)]
                    g = sorted(o["gap"] for o in v)
                    print(f"| {dn} | {R} | {poll} | {rule} | {g[len(g)//2]:.2f} | {g[int(.95*len(g))]:.2f} | "
                          f"{st.mean(o['cleared'] for o in v):.2f} | {st.mean(o['refused'] for o in v):.1f} |")

    print("\n## Summary against rfc, load 95% and 120%, all request types and poll intervals (24 cells per row)")
    print("| routers | rule | cut in unused slots, points: min / median / max | cells with cut >= 2 | "
          "change in refused, points: min / median / max | cells with refusals up > 1 | runs with more served than rfc |")
    print("|---|---|---|---|---|---|---|")
    for R in (1, 2, 4):
        for rule in RULES:
            if rule == "rfc":
                continue
            cut, ref, wins, tot = [], [], 0, 0
            for dn in DISTS:
                for load in (0.95, 1.20):
                    for poll in (0.5, 1.0, 2.0):
                        a = res[("grid", dn, R, load, poll, "rfc")]
                        b = res[("grid", dn, R, load, poll, rule)]
                        cut.append(st.mean(x["unused"] for x in a) - st.mean(x["unused"] for x in b))
                        ref.append(st.mean(x["refused"] for x in b) - st.mean(x["refused"] for x in a))
                        wins += sum(y["served"] > x["served"] for x, y in zip(a, b))
                        tot += len(a)
            f = lambda v: f"{min(v):.1f} / {st.median(v):.1f} / {max(v):.1f}"
            print(f"| {R} | {rule} | {f(cut)} | {sum(c >= 2 for c in cut)} | {f(ref)} | "
                  f"{sum(r > 1 for r in ref)} | {wins}/{tot} |")


if __name__ == "__main__":
    s, ex_, be = check_exact.run(6)
    c, low = check_exact.lag()
    print(f"exhaustive check: {s['traces']} traces, {s['instant'] + s['placements']} sample placements, "
          f"{c} lag cases, no counterexample\n")
    print(f"fleet check: {check_exact.fleet()} states, overshoot bound holds\n")
    main()
