"""Decode-only server against the ordinary one, same bursts: difference of the 5% watermark's gain, paired by request set. usage: python compare_ordinary.py"""
import json, statistics as st
T95 = 4.303
def rows(p):
    C = {}
    for l in open(p):
        r = json.loads(l); C[r["case"], str(r["rep"]), r["setting"], r["caching"]] = r
    return C
D, O = rows("results/decode.jsonl"), rows("../cpu-timing/results/bursts.jsonl")
g = lambda C, c, n, on: 100 * (C[c, n, "default", on]["seconds"] / C[c, n, "wm0.05", on]["seconds"] - 1)
cpu = lambda C, c, n: C[c, n, "default", True]["machine"]["name"][-2:]
print("| Caching | Workload | Decode only minus ordinary, points | 95% interval | On N2: decode only / ordinary (jobs) | On V3 |\n|---|---|---|---|---|---|")
for on in (False, True):
    for w in ("chat", "long"):
        cs = [f"{w}-{d}" for d in range(3)]
        x = [st.mean(g(D, c, str(n), on) for n in range(4)) - st.mean(g(O, c, str(n), on) for n in range(4)) for c in cs]; h = T95 * st.stdev(x) / 3 ** .5
        o = []
        for p in ("N2", "V3"):
            a, b = [[g(C, c, str(n), on) for c in cs for n in range(4) if cpu(C, c, str(n)) == p] for C in (D, O)]
            o.append(f"{st.mean(a):+.1f} / {st.mean(b):+.1f}% ({len(a)}, {len(b)})")
        print(f"| {'on' if on else 'off'} | {w} | {st.mean(x):+.1f} | {st.mean(x) - h:+.1f} to {st.mean(x) + h:+.1f} | {' | '.join(o)} |")
for on in (False, True):
    for w in ("chat", "long"):
        f = lambda C: st.mean(C[f"{w}-{d}", str(n), "default", on]["seconds"] - C[f"{w}-{d}", str(n), "wm0.05", on]["seconds"] for d in range(3) for n in range(4))
        b = lambda C: st.mean(C[f"{w}-{d}", str(n), "default", on]["seconds"] for d in range(3) for n in range(4))
        print("seconds saved", on, w, "decode", round(f(D)), "of", round(b(D)), "ordinary", round(f(O)), "of", round(b(O)))
