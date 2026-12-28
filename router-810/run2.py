"""Second round. python3 run2.py (all cores). Writes results2.json and prints the tables."""
import json, os, statistics as st
from concurrent.futures import ProcessPoolExecutor
import sim2
E = lambda m: ("exp", m)
CELLS = []
for m in (0.5, 4.0):
    for R in (2, 4):
        for late in (0, .1, .5, 1.5):
            CELLS += [("A", rule, dict(R=R, dist=E(m), late=late)) for rule in ("rfc", "netmin", "keep", "young")]
    for R in (1, 4):
        for clean in (0, .5, 2):
            CELLS += [("B", rule, dict(R=R, dist=E(m), cancel=(.2, clean))) for rule in ("rfc", "netmin", "keep", "rfckeep")]
    for R in (1, 2, 4):
        CELLS += [("C", rule, dict(R=R, dist=E(m), late=.1, cancel=(.2, .5))) for rule in ("rfc", "netmin", "keep", "young", "rfckeep")]
    CELLS += [("D", rule, kw) for kw in (dict(R=8, dist=E(m)), dict(R=1, dist=E(m), direct=.5)) for rule in ("rfc", "netmin", "keep")]
SEEDS = range(20); KEEP = ("refused", "unused", "used", "served", "wait99", "gave_up", "err05", "err95")

def one(job):
    c, s = job; _, rule, kw = CELLS[c]
    o = sim2.simulate(rule, seed=s, **kw)
    return c, s, {k: round(o[k], 4) for k in KEEP}

if __name__ == "__main__":
    out = [[None] * len(SEEDS) for _ in CELLS]
    with ProcessPoolExecutor(max(1, os.cpu_count() - 2)) as ex:
        for c, s, o in ex.map(one, [(c, s) for c in range(len(CELLS)) for s in SEEDS], chunksize=4):
            out[c][s] = o
    json.dump([dict(part=p, rule=r, args=kw, runs=out[i]) for i, (p, r, kw) in enumerate(CELLS)], open("results2.json", "w"))
    print("| part | setting | rule | refused % [range] | unused % [range] | reads low, 5th pct | p99 wait s |\n|---|---|---|---|---|---|---|")
    for i, (p, r, kw) in enumerate(CELLS):
        f = lambda k: [o[k] for o in out[i]]; g = lambda k: f"{st.mean(f(k)):.1f} [{min(f(k)):.1f}, {max(f(k)):.1f}]"
        n = ", ".join(f"{a} {b[1] if a == 'dist' else b}" for a, b in kw.items())
        print(f"| {p} | {n} | {r} | {g('refused')} | {g('unused')} | {st.mean(f('err05')):.0f} | {st.mean(f('wait99')):.1f} |")
