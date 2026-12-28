"""sim2 must equal sim when the new parts are off. Then: how often does each rule read low?"""
import sim, sim2
for rule in ("local", "rfc", "net", "netmin", "counters", "live", "share"):
    for kw in (dict(R=2, dist=("exp", .5)), dict(R=4, dist=("exp", 4.0), direct=.3), dict(R=1, lost=.2)):
        a, b = sim.simulate(rule, T=80, seed=3, **kw), sim2.simulate(rule, T=80, seed=3, **kw)
        assert a == b, (rule, kw)
print("sim2 equals sim with the new parts off")
# The gauge must equal a direct recount of the requests older than `late`. Recount from an event log.
src = open("sim2.py").read()
a = "                    enter(now)\n                    push(now + b, \"direct_end\", now)"
assert src.count(a) == 1
src = src.replace("    def enter(now):\n", "    def enter(now):\n        LOG.append([now, None])\n").replace(
    "    def leave(now, since):\n", "    def leave(now, since):\n        next(x for x in LOG if x[0] == since and x[1] is None)[1] = now\n").replace(
    "        elif kind == \"recv\":\n", "        elif kind == \"recv\":\n            CHECK(now, n_vis, n_worker)\n")
bad = 0
for late in (0, .1, .5, 1.5):
    for cancel in (None, (.2, .5)):
        LOG, seen = [], [0, 0]
        def CHECK(now, vis, present):
            want = sum(1 for s, e in LOG if s + late <= now and (e is None or e > now))
            here = sum(1 for s, e in LOG if s <= now and (e is None or e > now))
            seen[0] += 1; seen[1] += abs(vis - want) > 0 or here != present
        ns = {"LOG": LOG, "CHECK": CHECK}
        exec(compile(src, "sim2", "exec"), ns)
        ns["simulate"]("netmin", R=4, dist=("exp", .5), direct=.2, seed=9, late=late, cancel=cancel, T=40)
        print(f"late {late}, cancel {cancel}: {seen[0]} samples, {seen[1]} wrong")
        bad += seen[1]
assert not bad
print("ok")
