"""python judge_code.py RESULTS_DIR: the rules of PLAN.md for the code bursts. Time = end of the burst, seconds."""
import pathlib, statistics as st, sys
sys.dont_write_bytecode = True; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import analyze as A
K, S = (0, 1, 2, 4, 5), ("default", "wm0.02", "wm0.05")
by = {(r["setting"], r["load"], r["seed"]): r for r in A.load(next(pathlib.Path(sys.argv[1]).rglob("results.jsonl")))
      if r["phase"] == "code" and A.usable(r) and r["cancelled"] == 0}
lost = [(s, l, k) for s in S for l in ("burst1", "burst2") for k in K if (s, l, k) not in by]
if lost: sys.exit(f"INCOMPLETE, nothing is judged; missing or unusable: {lost}")
T = {(s, k): st.mean(by[s, l, k]["end"] for l in ("burst1", "burst2")) for s in S for k in K}
print("default, seconds per window", [round(T["default", k], 1) for k in K], "stops", [by["default", "burst1", k]["preemptions_run"] for k in K])
print("same schedule twice, largest difference %", round(max(100 * abs(by[s, "burst1", k]["end"] / by[s, "burst2", k]["end"] - 1) for s in S for k in K), 2))
ok = {}
for s in S[1:]:
    x = [100 * (T[s, k] / T["default", k] - 1) for k in K]; h = 2.776 * st.stdev(x) / 5 ** .5; m = st.mean(x); ok[s] = m, h
    print(f"{s}: time {m:+.2f}% [{m-h:+.2f}, {m+h:+.2f}]  windows {' '.join(f'{v:+.1f}' for v in x)}")
for n, s in (("K1", "wm0.02"), ("K2", "wm0.05")): print(n, "no harm:", "HELD" if sum(ok[s]) < 2 else "MISSED")
print("K3 means within 1.5% of the default:", "HELD" if all(abs(m) <= 1.5 for m, _ in ok.values()) else "MISSED")
print("K4 at most 5 stops per window under the default, 0 under a watermark:", "HELD" if all(by[s, l, k]["preemptions_run"] <= (5 if s == "default" else 0) for s in S for l in ("burst1", "burst2") for k in K) else "MISSED")
