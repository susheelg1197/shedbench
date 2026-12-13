#!/usr/bin/env python3
"""Chart each strategy's concurrency limit over time for one scenario.

    python3 limits.py results/main brownout gcl-aimd,gcl-vegas,gcl-gradient2,failsafe,aimd-ref
"""
import csv, json, math, os, statistics as st, sys
from collections import defaultdict
from analyze import BLUE, INK, MUTED, GRID, BAND, FONT, HERE

def main(d, sc, guards):
    spec = json.load(open(os.path.join(HERE, "scenarios.json")))[sc]
    data = {g: defaultdict(list) for g in guards}
    for r in csv.DictReader(open(os.path.join(d, "limits.csv"))):
        if r["scenario"] == sc and r["guard"] in data:
            data[r["guard"]][round(int(r["ms"]) / 500) * 0.5].append(float(r["limit"]))
    cols, pw, ph, gx, gy, L, top = 3, 210, 100, 44, 46, 44, 70
    rows = math.ceil(len(guards) / cols)
    W, H = L + cols * (pw + gx), top + rows * (ph + gy) + 10
    d0, d1 = spec["disturb"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {FONT}>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="16" y="26" font-size="16" font-weight="600" fill="{INK}">{sc}: concurrency limit chosen by each strategy</text>',
         f'<text x="16" y="46" font-size="12" fill="{MUTED}">Mean across runs. Shaded band is the disturbance. Each panel has its own scale.</text>']
    for i, g in enumerate(guards):
        pts = sorted((t, st.mean(v)) for t, v in data[g].items())
        if not pts:
            continue
        tmax, vmax = pts[-1][0], max(v for _, v in pts) * 1.1
        x0, y0 = L + (i % cols) * (pw + gx), top + (i // cols) * (ph + gy)
        X = lambda t: x0 + pw * t / tmax
        Y = lambda v: y0 + ph - ph * v / vmax
        o.append(f'<rect x="{X(d0):.1f}" y="{y0}" width="{X(d1)-X(d0):.1f}" height="{ph}" fill="{BAND}"/>')
        for v in (0, vmax / 1.1):
            o.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x0+pw}" y2="{Y(v):.1f}" stroke="{GRID}"/>')
            o.append(f'<text x="{x0-6}" y="{Y(v)+4:.1f}" font-size="10" fill="{MUTED}" text-anchor="end">{v:.0f}</text>')
        o.append(f'<text x="{x0}" y="{y0+ph+14}" font-size="10" fill="{MUTED}">0 s</text>')
        o.append(f'<text x="{x0+pw}" y="{y0+ph+14}" font-size="10" fill="{MUTED}" text-anchor="end">{tmax:.0f} s</text>')
        o.append(f'<polyline points="{" ".join(f"{X(t):.1f},{Y(v):.1f}" for t, v in pts)}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round"/>')
        o.append(f'<text x="{x0}" y="{y0-8}" font-size="12" font-weight="600" fill="{INK}">{g}</text>')
    o.append("</svg>")
    out = os.path.join(d, f"limits_{sc}.svg")
    open(out, "w").write("\n".join(o))
    for g in guards:
        pts = sorted((t, st.mean(v)) for t, v in data[g].items())
        pick = lambda t: next((v for tt, v in pts if tt >= t), float("nan"))
        print(f"{g:18s} limit at 4s {pick(4):6.1f}  at 14s {pick(14):6.1f}  at 20s {pick(20):6.1f}  at 29s {pick(29):6.1f}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(","))
