"""python judge_extra.py RESULTS_DIR: the rules of PLAN.md for the five extra chat repetitions."""
import pathlib, statistics as st, sys
sys.dont_write_bytecode = True; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import analyze as A
NEW, OLD, T = (3, 4, 6, 7, 8), (0, 1, 2), {5: 2.776, 8: 2.365}
rows = A.load(next(pathlib.Path(sys.argv[1]).rglob("results.jsonl")))
by = {(r["setting"], r["seed"]): r for r in rows if r["phase"] == "main" and r["work"] == "chat" and r["load"] == "above" and A.usable(r)}
lost = [(s, k) for k in NEW for s in ("default", "wm0.02", "wm0.05") if (s, k) not in by]
if lost: sys.exit(f"INCOMPLETE, nothing is judged; missing or unusable: {lost}")
def line(a, b, seeds, m="tok_per_s", pct=True):
    x = [100 * (by[a, k][m] / by[b, k][m] - 1) if pct else by[a, k][m] - by[b, k][m] for k in seeds]
    h = T[len(x)] * st.stdev(x) / len(x) ** .5
    return st.mean(x), h, x
def show(name, r): print(f"{name:52} {r[0]:+6.2f}  [{r[0]-r[1]:+.2f}, {r[0]+r[1]:+.2f}]  {' '.join(f'{v:+.1f}' for v in r[2])}")
r5, r2, d = line("wm0.05", "default", NEW), line("wm0.02", "default", NEW), line("wm0.02", "wm0.05", NEW)
show("5% against the default, new runs (decides)", r5); show("2% against the default, new runs (decides)", r2); show("2% against 5%, new runs", d)
show("first token, 5% minus the default, s, new runs", line("wm0.05", "default", NEW, "ttft_mean", False))
for s in ("wm0.05", "wm0.02"): show(f"{s} against the default, all eight", line(s, "default", OLD + NEW))
for name, r in (("X1 5% faster than the default", r5), ("X2 2% faster than the default", r2)): print(name, "HELD" if r[0] - r[1] > 0 else "MISSED")
print("X3 5% gains in each of the five runs", "HELD" if min(r5[2]) > 0 else "MISSED")
print("X4 mean gain of 5% between 8 and 20%", "HELD" if 8 <= r5[0] <= 20 else "MISSED")
print("X5 2% within 2 points of 5% on average", "HELD" if abs(d[0]) <= 2 else "MISSED")
