"""Judge the CPU timing runs against PREDICTIONS.md. usage: python judge.py RESULTS.jsonl [more.jsonl]   Standard library only."""
import json, sys
from collections import defaultdict
S = (("default", False), ("wm0.05", False), ("default", True), ("wm0.05", True))


def fit(rows):
    """Least squares for the three costs on step times of the caching-off runs of one machine: base, one-token part, other token.
    Weighted by 1/time, so that a few long steps do not decide everything."""
    A, y = [], []
    for r in rows:
        g = r["step_log"]
        for a, b in zip(g, g[1:]):
            d = b[0] - a[0]
            if d > 0:
                w = d ** -0.5
                A.append((w, w * a[1], w * a[2])); y.append(w * d)
    M = [[sum(p[i] * p[j] for p in A) for j in range(3)] + [sum(p[i] * q for p, q in zip(A, y))] for i in range(3)]
    for i in range(3):
        k = max(range(i, 3), key=lambda k: abs(M[k][i])); M[i], M[k] = M[k], M[i]
        for k in range(3):
            if k != i:
                f = M[k][i] / M[i][i]; M[k] = [u - f * v for u, v in zip(M[k], M[i])]
    return [M[i][3] / M[i][i] for i in range(3)]


def model(c, r):
    g = r["step_log"][:-1]
    return c[0] * len(g) + c[1] * sum(x[1] for x in g) + c[2] * sum(x[2] for x in g)


def main(paths):
    rows = [json.loads(l) for p in paths for l in open(p) if l.strip()]
    good = [r for r in rows if r["lengths_ok"] and r["ledger_ok"]]
    print(f"{len(rows)} runs, {len(good)} with correct lengths and counts; dropped: {[(r['case'], r['setting'], r['caching'], r['job']) for r in rows if r not in good]}")
    for name, on in (("K2 caching off", False), ("K1 caching on", True)):
        g = [r for r in good if r["caching"] == on]
        print(f"{name}: replay equal in {sum(bool(r['replay_ok']) for r in g)} of {len(g)}", [(r["case"], r["setting"], [r["stops"], r["steps"], r["scheduled"]], r["expected"]) for r in g if not r["replay_ok"]][:4])
    M = defaultdict(dict)
    for r in good:
        M[r["src"] if "src" in r else r["job"], r["case"], r.get("rep")][r["setting"], r["caching"]] = r
    M = {k: v for k, v in M.items() if len(v) == 4}
    gains, pred, errs = defaultdict(list), defaultdict(list), []
    print("\n| Set | Machine | Seconds: default off / 5% off / default on / 5% on | Gain off | Gain on | Modelled gain on | Model error on (default, 5%) |\n|---|---|---|---|---|---|---|")
    for k, m in sorted(M.items(), key=lambda kv: str(kv[0])):
        c = fit([m["default", False], m["wm0.05", False]])
        sec = {s: m[s]["seconds"] for s in S}
        off, on = (100 * (sec["default", x] / sec["wm0.05", x] - 1) for x in (False, True))
        mod = {s: model(c, m[s]) for s in S}
        e = [100 * (mod[s, True] / sec[s, True] - 1) for s in ("default", "wm0.05")]
        p = 100 * (mod["default", True] / mod["wm0.05", True] - 1)
        w = k[1].split("-")[0]
        gains[w, False].append(off); gains[w, True].append(on); pred[w].append(p); errs += e
        print(f"| {k[1]} | {m['default', False]['machine'].get('name')} | {' / '.join(f'{sec[s]:.0f}' for s in S)} | {off:+.1f}% | {on:+.1f}% | {p:+.1f}% | {e[0]:+.1f}, {e[1]:+.1f}% |")
    mean = lambda x: sum(x) / len(x)
    if not M:
        return print("no complete set of four")
    print()
    for w in sorted({k[0] for k in gains}):
        print(f"{w}: gain off {mean(gains[w, False]):+.1f}%, on {mean(gains[w, True]):+.1f}% ({min(gains[w, True]):+.1f} to {max(gains[w, True]):+.1f}), modelled on {mean(pred[w]):+.1f}%, {len(gains[w, True])} machines")
    W = sorted({k[0] for k in gains})
    print("K3", all(x > 0 for w in W for x in gains[w, False]), "| K4", all(mean(gains[w, True]) < mean(gains[w, False]) for w in W), "| K5", all(mean(gains[w, True]) > 0 for w in W),
          f"| K6 {sum(abs(e) <= 5 for e in errs)} of {len(errs)} within 5%:", sum(abs(e) <= 5 for e in errs) >= 0.9 * len(errs),
          "| K7", {w: round(mean(pred[w]) - mean(gains[w, True]), 1) for w in W}, all(abs(mean(pred[w]) - mean(gains[w, True])) <= 2 for w in W))


if __name__ == "__main__":
    main(sys.argv[1:])
