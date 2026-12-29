"""The paper's settings (rec) and the same with the median (med) on F and G, the last two of the paper's 19 services. Reuses ../generate.py.
Run here with trace.json being envoy-check/envoy-remedy/trace_ordered.json."""
t = open("../generate.py").read()
for a, b in (('"../.."', '"../../.."'), ('"../../first-run/envoy.json"', '"../../../first-run/envoy.json"'),
             ("new = [k for k in T if k.split(\"/\")[1] not in done]; assert len(new) == 12", 'new = [next(k for k in T if k.endswith(x)) for x in ("qZBCJ-X_MI", "VMyh749EU9")]'),
             ('f"T{i:02d}_{q}"', 'f"{\'FG\'[i]}_{q}"'), ('f"T{i:02d} {k:24s}"', 'f"{\'FG\'[i]} {k:24s}"'),
             ("range(6)", "range(1)"), ("arms[g::6]", "arms"), ('f"envoy-rt{g}.json"', '"envoy-fg.json"'), ('f"arms-rt{g}.json"', '"arms-fg.json"')):
    assert t.count(a) == 1, a; t = t.replace(a, b)
exec(t)
