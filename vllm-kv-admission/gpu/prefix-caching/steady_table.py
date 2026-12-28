"""usage: python steady_table.py   (reads steady_0.json, steady_1.json)"""
import json, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
R = {(c, r["work"], r["load"], r["setting"], r["seed"]): r for c in (0, 1) for r in json.load(open(f"steady_{c}.json"))}
print("| Workload | Load | Setting | Caching | Stops | Computed tokens | Mean first token, s | Served tokens/s against the default, each set |")
print("|---|---|---|---|---|---|---|---|")
for w in ("chat", "long"):
    for l in ("near", "above"):
        for s in ("default", "wm0.02", "wm0.05", "full"):
            for c in (0, 1):
                g = [R[c, w, l, s, d] for d in range(3)]
                x = [100 * (r["tok_per_s"] / R[c, w, l, "default", d]["tok_per_s"] - 1) for d, r in enumerate(g)]
                m = lambda k: sum(r[k] for r in g) / 3
                print(f"| {w} | {l} | {s} | {'on' if c else 'off'} | {m('preemptions'):.0f} | {m('computed_tokens'):.0f} | {m('ttft_mean'):.1f} | {sum(x)/3:+.1f} ({', '.join(f'{v:+.1f}' for v in x)}) |")
