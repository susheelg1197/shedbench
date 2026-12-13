#!/usr/bin/env python3
"""Turn a results folder from matrix.py into tables and charts.

    python3 analyze.py results/main

Writes summary.md, bars_<scenario>.svg and timeline_<scenario>.svg.
Standard library only.
"""
import csv, json, math, os, statistics as st, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
       9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
       19: 2.093, 24: 2.064, 29: 2.045}
BLUE, INK, MUTED, GRID, BAND = "#257de0", "#191919", "#666666", "#e6e6e6", "#f3f3f3"
FONT = 'font-family="-apple-system,Helvetica,Arial,sans-serif"'

def ci95(v):
    if len(v) < 2:
        return 0.0
    df = len(v) - 1
    t = T95.get(df) or T95[max(k for k in T95 if k <= df)]
    return t * st.stdev(v) / math.sqrt(len(v))

def load(d, name):
    with open(os.path.join(d, name)) as f:
        return list(csv.DictReader(f))

def recovery(rows, end):
    """Seconds after the disturbance ends until at least 95% of requests are
    answered in time in every later second. None if that never happens."""
    rows = sorted(rows, key=lambda r: int(r["second"]))
    rows = [r for r in rows if int(r["offered"]) > 50]  # drop a partial last second
    ok = [(int(r["second"]), int(r["good"]) >= 0.95 * int(r["offered"])) for r in rows]
    first = None
    for s, good in ok:
        if s < end:
            continue
        if good and first is None:
            first = s
        if not good:
            first = None
    return None if first is None else first - end

def main(d):
    scen = json.load(open(os.path.join(HERE, "scenarios.json")))
    S, T = load(d, "summary.csv"), load(d, "timeline.csv")
    order = []
    for r in S:
        if r["guard"] not in order:
            order.append(r["guard"])
    pref = ["none", "ratelimit", "static", "aimd-ref", "gcl-aimd", "gcl-aimd-fastwin",
            "gcl-vegas", "gcl-gradient2", "failsafe", "codel"]
    order = [g for g in pref if g in order] + [g for g in order if g not in pref]
    tl = defaultdict(list)
    for r in T:
        tl[(r["scenario"], r["guard"], r["repeat"])].append(r)

    md = ["# Results: " + os.path.basename(os.path.normpath(d)), ""]
    errs = sum(int(r["errors"]) for r in S)
    lag = max(float(r["max_sched_lag_ms"]) for r in S)
    svc = st.mean(float(r["mean_service_ms"]) for r in S)
    md += [f"{len(S)} runs. Harness errors: {errs}. Worst load-generator lag: {lag:.1f} ms. "
           f"Mean measured service time: {svc:.2f} ms (nominal 10).", ""]
    for sc in [s for s in scen if any(r["scenario"] == s for r in S)]:
        end = scen[sc]["disturb"][1]
        md += [f"## {sc}", "", scen[sc]["about"], "",
               "| Strategy | Runs | Answered in time | Share of capacity reference | Rejected | Late | p99 of answered (ms) | Recovery (s) | Attempts per request |",
               "|---|---|---|---|---|---|---|---|---|"]
        bars = []
        for g in order:
            rows = [r for r in S if r["scenario"] == sc and r["guard"] == g]
            if not rows:
                continue
            good = [100 * int(r["good"]) / int(r["offered"]) for r in rows]
            ofb = [100 * int(r["good"]) / float(r["bound_good"]) for r in rows]
            rej = st.mean(100 * int(r["rejected"]) / int(r["offered"]) for r in rows)
            late = st.mean(100 * int(r["late"]) / int(r["offered"]) for r in rows)
            p99 = st.mean(float(r["p99_ms"]) for r in rows)
            amp = st.mean(int(r["attempts"]) / int(r["offered"]) for r in rows)
            rec = [recovery(tl[(sc, g, r["repeat"])], end) for r in rows]
            never = sum(1 for x in rec if x is None)
            got = sorted(x for x in rec if x is not None)
            rtxt = "never" if not got else f"{st.median(got):.0f} (max {got[-1]})"
            if got and never:
                rtxt += f", never in {never}/{len(rec)}"
            bound = st.mean(100 * float(r["bound_good"]) / int(r["offered"]) for r in rows)
            md.append(f"| {g} | {len(rows)} | {st.mean(good):.1f}% ± {ci95(good):.1f} | {st.mean(ofb):.1f}% | "
                      f"{rej:.1f}% | {late:.1f}% | {p99:.0f} | {rtxt} | {amp:.2f} |")
            bars.append((g, st.mean(good), ci95(good), bound))
        md += ["", f"![{sc} bars](bars_{sc}.svg)", "", f"![{sc} timeline](timeline_{sc}.svg)", ""]
        open(os.path.join(d, f"bars_{sc}.svg"), "w").write(bar_chart(sc, scen[sc]["about"], bars))
        open(os.path.join(d, f"timeline_{sc}.svg"), "w").write(
            timeline_chart(sc, scen[sc], [g for g in order if any(k[0] == sc and k[1] == g for k in tl)], tl))
    md += ["Answered in time is the mean over runs with a 95% confidence interval (Student t).",
           "The capacity reference is an estimate of what the worker pool could answer in time, from the service times the server measured. It is not a strict limit: when the service cancels overdue work, a run can exceed it.",
           "Recovery is the median time after the disturbance ends until every later second has at least 95% answered in time.", ""]
    open(os.path.join(d, "summary.md"), "w").write("\n".join(md))
    print("\n".join(md))

def bar_chart(sc, about, bars):
    L, R, top, rowh = 130, 70, 64, 30
    W, H = 760, top + rowh * len(bars) + 46
    pw = W - L - R
    x = lambda v: L + pw * v / 100
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {FONT}>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="16" y="26" font-size="16" font-weight="600" fill="{INK}">{sc}: requests answered in time</text>',
         f'<text x="16" y="46" font-size="12" fill="{MUTED}">{about} Mean of runs; whisker is the 95% interval; tick marks the capacity reference.</text>']
    for v in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{x(v):.1f}" y1="{top}" x2="{x(v):.1f}" y2="{H-40}" stroke="{GRID}"/>')
        o.append(f'<text x="{x(v):.1f}" y="{H-22}" font-size="11" fill="{MUTED}" text-anchor="middle">{v}%</text>')
    for i, (g, m, c, b) in enumerate(bars):
        y = top + i * rowh + 6
        o.append(f'<text x="{L-10}" y="{y+13}" font-size="12" fill="{INK}" text-anchor="end">{g}</text>')
        o.append(f'<path d="M{L},{y} h{max(x(m)-L-4,0):.1f} a4,4 0 0 1 4,4 v10 a4,4 0 0 1 -4,4 h-{max(x(m)-L-4,0):.1f} z" fill="{BLUE}">'
                 f'<title>{g}: {m:.1f}% ± {c:.1f} (capacity reference {b:.1f}%)</title></path>')
        o.append(f'<line x1="{x(m-c):.1f}" y1="{y+9}" x2="{x(m+c):.1f}" y2="{y+9}" stroke="{INK}" stroke-width="1.5"/>')
        o.append(f'<line x1="{x(b):.1f}" y1="{y-3}" x2="{x(b):.1f}" y2="{y+21}" stroke="{MUTED}" stroke-width="2"/>')
        o.append(f'<text x="{max(x(m+c), x(b))+8:.1f}" y="{y+13}" font-size="12" fill="{INK}">{m:.1f}%</text>')
    o.append("</svg>")
    return "\n".join(o)

def timeline_chart(sc, spec, guards, tl):
    cols = 3
    rows = math.ceil(len(guards) / cols)
    pw, ph, gx, gy, L, top = 210, 90, 36, 44, 40, 70
    W, H = L + cols * (pw + gx), top + rows * (ph + gy) + 10
    series, tmax = {}, 0
    for g in guards:
        per = defaultdict(list)
        for (s, gg, rep), rws in tl.items():
            if s == sc and gg == g:
                for r in rws:
                    if int(r["offered"]) > 50:
                        per[int(r["second"])].append(100 * int(r["good"]) / int(r["offered"]))
        series[g] = sorted((s, st.mean(v)) for s, v in per.items())
        tmax = max(tmax, max(s for s, _ in series[g]))
    d0, d1 = spec["disturb"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {FONT}>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="16" y="26" font-size="16" font-weight="600" fill="{INK}">{sc}: share answered in time, second by second</text>',
         f'<text x="16" y="46" font-size="12" fill="{MUTED}">Mean across runs. The shaded band is the disturbance. Each panel runs 0 to 100%.</text>']
    for i, g in enumerate(guards):
        x0, y0 = L + (i % cols) * (pw + gx), top + (i // cols) * (ph + gy)
        X = lambda s: x0 + pw * s / max(tmax, 1)
        Y = lambda v: y0 + ph - ph * v / 100
        o.append(f'<rect x="{X(d0):.1f}" y="{y0}" width="{X(d1)-X(d0):.1f}" height="{ph}" fill="{BAND}"/>')
        for v in (0, 50, 100):
            o.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x0+pw}" y2="{Y(v):.1f}" stroke="{GRID}"/>')
        o.append(f'<text x="{x0-6}" y="{Y(100)+4:.1f}" font-size="10" fill="{MUTED}" text-anchor="end">100</text>')
        o.append(f'<text x="{x0-6}" y="{Y(0)+4:.1f}" font-size="10" fill="{MUTED}" text-anchor="end">0</text>')
        o.append(f'<text x="{x0}" y="{y0+ph+14}" font-size="10" fill="{MUTED}">0 s</text>')
        o.append(f'<text x="{x0+pw}" y="{y0+ph+14}" font-size="10" fill="{MUTED}" text-anchor="end">{tmax} s</text>')
        pts = " ".join(f"{X(s):.1f},{Y(v):.1f}" for s, v in series[g])
        o.append(f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round"/>')
        o.append(f'<text x="{x0}" y="{y0-8}" font-size="12" font-weight="600" fill="{INK}">{g}</text>')
    o.append("</svg>")
    return "\n".join(o)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/main")
