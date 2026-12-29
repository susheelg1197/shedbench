"""Judge BLOCK-PLAN.md. usage: python judge_block.py out.jsonl ..."""
import json, statistics as st, sys
I = (0, 1, 2, 3, 4, 6, 7, 8); C = {}
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)):
        s, b = r["setting"].split("+bs"); k = int(r["case"].split("-")[2]), s, int(b)
        assert k not in C, ("two rows", k); assert r["lengths_ok"] and r["ledger_ok"] and r["caching"] and r["load"] is None, ("bad row", k); C[k] = r
miss = [(d, s, b) for d in I for s in ("default", "wm0.02") for b in (32, 128) if (d, s, b) not in C]
assert not miss, ("NOT JUDGED, missing", miss)
assert all(len({C[d, s, b]["machine"]["name"] for s in ("default", "wm0.02") for b in (32, 128)}) == 1 for d in I)


def ci(x):
    h = 2.365 * st.stdev(x) / 8 ** .5; return st.mean(x), st.mean(x) - h, st.mean(x) + h
T = lambda d, s, b: C[d, s, b]["window"]["tok_per_s"]
G = {b: [100 * (T(d, "wm0.02", b) / T(d, "default", b) - 1) for d in I] for b in (32, 128)}
print("| Blocks of | Default, tokens/s | 2%, tokens/s | Gain in each set | Mean (95% interval) | Stops, default / 2% |\n|---|---|---|---|---|---|")
for b in (32, 128):
    m, lo, hi = ci(G[b]); print(f"| {b} | {st.mean(T(d, 'default', b) for d in I):.1f} | {st.mean(T(d, 'wm0.02', b) for d in I):.1f} | {', '.join(f'{x:+.1f}' for x in G[b])} | {m:+.1f}% ({lo:+.1f} to {hi:+.1f}) | {sum(C[d, 'default', b]['stops'] for d in I)} / {sum(C[d, 'wm0.02', b]['stops'] for d in I)} |")
base = ', '.join(f'{100 * (T(d, "default", 128) / T(d, "default", 32) - 1):+.1f}' for d in I)
D = ci([a - b for a, b in zip(G[128], G[32])]); print(f"\n128 minus 32: {D[0]:+.1f} points ({D[1]:+.1f} to {D[2]:+.1f})")
print(f"default, 128 against 32: {base}%\n")
fewer = sum(C[d, "wm0.02", b]["stops"] < C[d, "default", b]["stops"] for d in I for b in (32, 128))
for n, ok, v in (("E1", ci(G[128])[0] > 0, f"{ci(G[128])[0]:+.1f}%"), ("E2", ci(G[128])[1] > 0, f"from {ci(G[128])[1]:+.1f}"), ("E3", 1.5 <= ci(G[32])[0] <= 8, f"{ci(G[32])[0]:+.1f}%"), ("E4", D[1] <= 0 <= D[2], f"{D[1]:+.1f} to {D[2]:+.1f}"), ("E5", fewer == 16, f"{fewer} of 16")): print(f"- {n}: {'HELD' if ok else 'MISSED'} ({v})")
