"""Judge the CPU timing runs against PREDICTIONS.md. usage: python judge.py RESULTS.jsonl [more.jsonl]   Standard library only.
Every planned run that is missing or wrong is printed. A verdict needs all its runs; otherwise it says NOT JUDGED."""
import json, sys
from collections import defaultdict
S = (("default", False), ("wm0.05", False), ("default", True), ("wm0.05", True))
CASES = [f"{w}-{i}" for w in ("long", "chat") for i in range(3)]


def solve(A, y, w):
    M = [[sum(k * p[i] * p[j] for p, k in zip(A, w)) for j in range(3)] + [sum(k * p[i] * q for p, q, k in zip(A, y, w))] for i in range(3)]
    for i in range(3):
        k = max(range(i, 3), key=lambda k: abs(M[k][i])); M[i], M[k] = M[k], M[i]
        for k in range(3):
            if k != i:
                f = M[k][i] / M[i][i]; M[k] = [u - f * v for u, v in zip(M[k], M[i])]
    return [M[i][3] / M[i][i] for i in range(3)]


def steps(r):
    g = r["step_log"]
    return [((1, a[1], a[2]), b[0] - a[0]) for a, b in zip(g, g[1:])]


def fit(rows):
    """Three costs (step, one-token part, other token) from the step times of one job's caching-off runs.
    Weight 1/fitted time, not 1/measured time: the latter favours steps that happened to be fast."""
    d = [x for r in rows for x in steps(r)]
    A, y = [x[0] for x in d], [x[1] for x in d]
    c = solve(A, y, [1.0] * len(A))
    floor = sorted(y)[len(y) // 2] / 10
    for _ in range(10):
        c = solve(A, y, [1 / max(floor, sum(u * v for u, v in zip(c, p))) for p in A])
    return c


def model(c, r):
    return sum(sum(u * v for u, v in zip(c, p)) for p, _ in steps(r))


def stalled(c, r):
    """Share of the time in steps that took over 3 times the fitted time."""
    d = steps(r)
    return 100 * sum(t for p, t in d if t > 3 * sum(u * v for u, v in zip(c, p))) / sum(t for _, t in d)


mean = lambda x: sum(x) / len(x)
rng = lambda x: f"{mean(x):+.1f}% ({min(x):+.1f} to {max(x):+.1f})"


def main(paths, reps):
    rows = [json.loads(l) for p in paths for l in open(p) if l.strip()]
    cell = {}
    for r in rows:
        k = r["case"], str(r["rep"]), r["setting"], r["caching"]
        if k in cell:
            raise SystemExit(f"two rows for {k}: a job was run again; decide by hand which one counts, and say so")
        cell[k] = r
    want = [(c, n, s, o) for n in reps for c in CASES for s, o in S]
    missing = [k for k in want if k not in cell]
    wrong = [k for k in want if k in cell and not (cell[k]["lengths_ok"] and cell[k]["ledger_ok"])]
    print(f"{len(want)} runs planned, {len(want) - len(missing)} there. Missing: {missing or 'none'}. Wrong lengths or token counts: {wrong or 'none'}")
    V = {}
    for name, on in (("K2", False), ("K1", True)):
        g = [k for k in want if k[3] == on]
        eq = [k for k in g if k in cell and cell[k]["replay_ok"]]
        print(f"{name} caching {'on' if on else 'off'}: replay equal in {len(eq)} of {len(g)}; default runs alone {sum(k[2] == 'default' for k in eq)} of {len(g) // 2}")
        for k in g:
            if k in cell and not cell[k]["replay_ok"]:
                r = cell[k]; print("   differs", k, [r["stops"], r["steps"], r["scheduled"]], "expected", r["expected"])
        V[name] = len(eq) == len(g) if not any(k in missing for k in g) else (False if any(k in cell and not cell[k]["replay_ok"] for k in g) else None)
    good = {k: r for k, r in cell.items() if k in want and k not in wrong}
    off, on, pred, eD, eW, same, inn, noise = (defaultdict(list) for _ in range(8))
    print("\n| Set, repetition | Seconds: default off / 5% off / default on / 5% on | Gain off | Gain on | Modelled gain on | Model error on (default, 5%) | Error on its own runs | Time in stalled steps, most |\n|---|---|---|---|---|---|---|---|")
    for c in CASES:
        for n in reps:
            m = {s: good.get((c, n, *s)) for s in S}
            w = c.split("-")[0]
            if m[S[0]] and m[S[1]]:
                off[w].append(100 * (m[S[0]]["seconds"] / m[S[1]]["seconds"] - 1))
            if not all(m.values()):
                continue
            sec = [m[s]["seconds"] for s in S]
            k = fit([m[S[0]], m[S[1]]])
            mod = [model(k, m[s]) for s in S]
            err = [100 * (a / b - 1) for a, b in zip(mod, sec)]
            on[w].append(100 * (sec[2] / sec[3] - 1)); pred[w].append(100 * (mod[2] / mod[3] - 1))
            eD[w].append(err[2]); eW[w].append(err[3]); inn[w] += err[:2]
            same[w].append(100 * (sec[0] / sec[2] - 1)); noise[w].append(100 * (sec[1] / sec[3] - 1))
            print(f"| {c}, {n} | {' / '.join(f'{x:.0f}' for x in sec)} | {off[w][-1]:+.1f}% | {on[w][-1]:+.1f}% | {pred[w][-1]:+.1f}% | {err[2]:+.1f}, {err[3]:+.1f}% | {err[0]:+.1f}, {err[1]:+.1f}% | {max(stalled(k, m[s]) for s in S):.1f}% |")
    W, full = ("long", "chat"), 3 * len(reps)
    print()
    for w in W:
        if on[w]:
            print(f"{w}: gain off {rng(off[w])}; gain on {rng(on[w])}; modelled {rng(pred[w])}; {len(on[w])} of {full} jobs complete")
            print(f"   noise: the 5% runs do almost the same work with caching on and off, yet differ by {rng(noise[w])}")
            print(f"   model error, caching on, default runs {rng(eD[w])}; guess 'as slow as with caching off' would miss by {rng(same[w])}")
            print(f"   K7 beside simple guesses: model misses the mean gain by {mean(pred[w]) - mean(on[w]):+.1f} points, 'no gain' by {-mean(on[w]):+.1f}, 'same gain as off' by {mean(off[w]) - mean(on[w]):+.1f}")
    a, b = all(len(off[w]) == full for w in W), all(len(on[w]) == full for w in W)
    e = [x for w in W for x in eD[w] + eW[w]]; d = [x for w in W for x in eD[w]]
    V["K3"] = all(x > 0 for w in W for x in off[w]) if a or any(x <= 0 for w in W for x in off[w]) else None
    V["K4"] = all(mean(on[w]) < mean(off[w]) for w in W) if a and b else None
    V["K5"] = all(mean(on[w]) > 0 for w in W) if b else None
    V["K6"] = sum(abs(x) <= 5 for x in e) >= 0.9 * len(e) if b else None
    V["K7"] = all(abs(mean(pred[w]) - mean(on[w])) <= 2 for w in W) if b else None
    print(f"\nK6 counts: all {sum(abs(x) <= 5 for x in e)} of {len(e)} within 5%; default runs alone {sum(abs(x) <= 5 for x in d)} of {len(d)}")
    print(" | ".join(f"{k} {'NOT JUDGED' if V[k] is None else 'HELD' if V[k] else 'FAILED'}" for k in sorted(V)))
    if not (V["K1"] and V["K2"]):
        print("A replay count differs or is missing: K4 to K7 are not used until the cause is known.")
    return V


if __name__ == "__main__":
    a = sys.argv[1:]
    reps = a.pop(0)[7:].split(",") if a[0].startswith("--reps=") else ["0", "1"]
    main(a, reps)
