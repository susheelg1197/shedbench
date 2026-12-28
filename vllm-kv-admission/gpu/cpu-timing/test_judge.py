"""The judge on made-up runs with known costs. Every fault a reviewer found must be caught."""
import contextlib, copy, io, json, os, random, tempfile
import judge
C = (0.02, 0.004, 0.001)


def rows(noise=0.2, stall=0.0, seed=1):
    R, out = random.Random(seed), []
    for case in judge.CASES:
        for rep in "01":
            for s, on in judge.S:
                t, g = 0.0, []
                for i in range(1500):
                    a, b = R.randint(5, 40), 0 if R.random() < .8 else {("default", False): 900, ("default", True): 600}.get((s, on), 400)
                    g.append([t, a, b])
                    t += (C[0] + C[1] * a + C[2] * b) * max(.05, R.gauss(1, noise)) * (10 if R.random() < stall else 1)
                out.append(dict(case=case, rep=rep, setting=s, caching=on, seconds=t, stops=1, steps=2, scheduled=3, expected=[1, 2, 3], replay_ok=True,
                                lengths_ok=True, ledger_ok=True, step_log=g + [[t, 0, 0]]))
    return out


def run(rs):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        f.write("\n".join(json.dumps(r) for r in rs))
    b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b):
            v = judge.main([f.name], ["0", "1"])
    finally:
        os.unlink(f.name)
    return v, b.getvalue()


for n, st in ((.05, 0), (.2, 0), (.3, 0), (.05, .005)):
    v, o = run(rows(n, st))
    assert all(v.values()), (n, st, v, o)
    print("noise", n, "stalls", st, "all held;", [x for x in o.splitlines() if x.startswith("K6 counts")][0])
base = rows(.05)
x = copy.deepcopy(base); x[2]["ledger_ok"] = x[2]["replay_ok"] = False
v, o = run(x); assert v["K1"] is False and v["K5"] is None and "23 of" not in o.split("K1")[0]; print("a wrong count is caught")
v, o = run(base[:5] + base[6:]); assert v["K3"] is None and v["K2"] is None and "Missing: [(" in o; print("a missing run is caught")
v, o = run([r for r in base if r["case"][0] == "l"]); assert all(v[k] is None for k in v); print("a missing workload is not judged")
x = copy.deepcopy(base[:2] + base[4:]); x[0]["seconds"] = x[1]["seconds"] * .9
v, o = run(x); assert v["K3"] is False; print("a slower pair counts although its caching-on runs crashed")
try:
    run(base + base[:1]); raise AssertionError
except SystemExit:
    print("a repeated run stops the judge")
