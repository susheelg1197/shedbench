"""Judge the steady CPU runs against STEADY-PLAN.md. usage: python judge_steady.py ROWS.jsonl PREDICTED.json [chat|long]"""
import json, sys
S = (("default", False), ("wm0.05", False), ("default", True), ("wm0.05", True))


def main(path, predicted, work="chat"):
    cell = {}
    for l in open(path):
        r = json.loads(l); k = r["case"], str(r["rep"]), r["setting"], r["caching"]
        if not r["case"].startswith(f"steady-{work}"): continue
        if k in cell: raise SystemExit(f"two rows for {k}: decide by hand which one counts, and say so")
        cell[k] = r
    want = [(f"steady-{work}-{d}", str(n), *s) for n in range(4) for d in range(3) for s in S]
    if set(cell) - set(want): raise SystemExit(f"rows that were not planned: {sorted(set(cell) - set(want))}")
    if len({(k[0], k[1], r["machine"]["name"]) for k, r in cell.items()}) != len({k[:2] for k in cell}): raise SystemExit("a job ran on two machines")
    missing = [k for k in want if k not in cell]
    wrong = [k for k in want if k in cell and not (cell[k]["lengths_ok"] and cell[k]["ledger_ok"])]
    print(f"{len(want)} runs planned, {len(want) - len(missing)} there. Missing: {missing or 'none'}. Wrong lengths or token counts: {wrong or 'none'}")
    P = {(r["seed"], r["setting"], r["caching"]): r["tok_per_s"] for r in json.load(open(predicted)) if r["work"] == work}
    G = {}
    for on in (False, True):
        g = G[on] = {}
        for d in range(3):
            for n in range(4):
                a, b = ((f"steady-{work}-{d}", str(n), s, on) for s in ("default", "wm0.05"))
                if all(k in cell and k not in wrong for k in (a, b)):
                    g[d, n] = 100 * (cell[b]["window"]["tok_per_s"] / cell[a]["window"]["tok_per_s"] - 1)
            x = [v for (e, _), v in g.items() if e == d]
            print(f"caching {'on ' if on else 'off'} set {d}: {', '.join(f'{v:+.1f}' for v in x)}%; predicted {100 * (P[d, 'wm0.05', on] / P[d, 'default', on] - 1):+.1f}%")
        if g:
            print(f"   mean {sum(g.values()) / len(g):+.1f}%, above zero in {sum(v > 0 for v in g.values())} of {len(g)}")
    if len(G[False]) < 12 or len(G[True]) < 12:
        return print("NOT JUDGED: pairs are missing") or None
    m = {on: sum(G[on].values()) / 12 for on in G}
    if m[False] < 1:
        v = f"NOT REPRODUCED: caching off gained {m[False]:+.1f}%, below 1%, so this machine does not show the T4 case (caching on: {m[True]:+.1f}%)"
    elif m[True] < 1:
        v = "GONE: below 1% with caching on"
    elif sum(x > 0 for x in G[True].values()) >= 9:
        v = "CONFIRMED: a smaller gain with caching on" if m[True] < m[False] else "CONFIRMED, but not smaller than with caching off"
    else:
        v = "NOT SETTLED"
    print(v)
    return v


if __name__ == "__main__":
    main(*sys.argv[1:])
