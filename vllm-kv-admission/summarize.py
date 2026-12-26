"""Print tables from the grid. Mean over seeds, [min, max] in brackets."""
import json
import sys

rows = json.load(open(sys.argv[1]))
RULES = ["default", "wm0.02", "wm0.05", "full", "frac0.25"]
cell = {}
for r in rows:
    cell.setdefault((r["pc"], r["kind"], r["arrival"], r["slack"], r["rule"]), {})[r["seed"]] = r


def f(runs, key, nd=1):
    v = [r[key] for r in runs.values() if r[key] is not None]
    return f"{sum(v)/len(v):.{nd}f} [{min(v):.{nd}f}, {max(v):.{nd}f}]" if v else "-"


for pc in (False, True):
    print(f"\n## Prefix caching {'on' if pc else 'off'}")
    for kind in ("short", "heavy"):
        for arr in ("burst", "steady"):
            print(f"\n**{kind}, {arr}**\n")
            print("| Cap | Rule | Preemptions | Recomputed % | Blocks free % while requests wait "
                  "| Tokens per step | vs default % | Computed tokens vs default % "
                  "| Mean wait, steps | p99 wait | Mean tokens per batch |")
            print("|---|---|---|---|---|---|---|---|---|---|---|")
            for sl in ("1x", "4x", "16x", "4x-own", "16x-own"):
                base = cell[pc, kind, arr, sl, "default"]
                for ru in RULES:
                    if ru in RULES[:3] and sl != "1x":
                        for s, r in cell[pc, kind, arr, sl, ru].items():
                            assert {**r, "slack": 0} == {**cell[pc, kind, arr, "1x", ru][s], "slack": 0}
                        continue  # checked: the cap does not change these rows
                    c = cell[pc, kind, arr, sl, ru]
                    d = {s: dict(t=100 * (c[s]["tok_per_step"] / base[s]["tok_per_step"] - 1),
                                 c=100 * (c[s]["scheduled"] / base[s]["scheduled"] - 1)) for s in c}
                    print("|", "any" if ru in RULES[:3] else sl, "|", ru, "|",
                          f(c, "preemptions", 0), "|", f(c, "recomputed_pct"), "|", f(c, "free_pct"), "|",
                          f(c, "tok_per_step", 2), "|", f(d, "t"), "|", f(d, "c"), "|",
                          f(c, "wait_mean", 0), "|", f(c, "wait_p99", 0), "|", f(c, "mean_batch", 0), "|")
