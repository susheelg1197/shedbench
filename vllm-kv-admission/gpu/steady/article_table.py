"""Table rows for the article, from unrounded values: python article_table.py results.jsonl WORK"""
import sys, pathlib, statistics as s
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.dont_write_bytecode = True
import analyze as A
N = {"default": "Default", "wm0.02": "Watermark 2%", "wm0.05": "Watermark 5%", "full": "Full, exact limit"}
f = lambda v: "0.0" if f"{v:+.1f}" in ("+0.0", "-0.0") else f"{v:+.1f}"
def lines(path, work):
    T = A.table(A.load(path), work); out = []
    for l, x in (("below", "0.85"), ("near", "1.0"), ("above", "1.4")):
        for k in A.SETTINGS:
            r = T.get(f"{l} {k}")
            if not r: continue
            if k == "default": a = b = ""
            else:
                v = r["vs_default"]; m = s.mean(v); h = A.T95 * s.stdev(v) / len(v) ** .5
                a = ", ".join(map(f, v)) + "%"; b = f"{f(m-h)} to {f(m+h)}%"
            ge = lambda c: "at least " if c else ""
            cells = [x if k == "default" else "", N[k], f"{r['tok_per_s']:.0f}", a, b, f"{ge(r['ttft_censored'])}{r['ttft_mean']:.1f} s", f"{ge(r['pause_censored'])}{r['pause_max']:.1f} s"]
            out.append("|" + "|".join(f" {c} " if c else " " for c in cells) + "|")
    return out
if __name__ == "__main__": print("\n".join(lines(*sys.argv[1:3])))
