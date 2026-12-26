"""Usage: run_suite.py REPO OUTDIR name=REV_OR_FILE ...

Runs scenario_suite_test.go.txt against each version of weightedfairshare.go (a git revision of REPO,
or a file) with go test -overlay, and writes OUTDIR/table.md. REPO's working tree is not changed.
"""
import glob, json, os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
repo, out = map(os.path.abspath, sys.argv[1:3])
versions = [a.split("=", 1) for a in sys.argv[3:]]
rel = "pkg/epp/framework/plugins/flowcontrol/fairness/weightedfairshare"
os.makedirs(out, exist_ok=True)

for name, src in versions:
    code = open(src).read() if os.path.isfile(src) else subprocess.check_output(
        ["git", "-C", repo, "show", f"{src}:{rel}/weightedfairshare.go"], text=True)
    go, tsv = f"{out}/{name}.go.src", f"{out}/{name}.tsv"
    open(go, "w").write(code)
    open(tsv, "w").close()
    replace = {f: "" for f in glob.glob(f"{repo}/{rel}/*_test.go")}  # drop the version's own tests
    replace[f"{repo}/{rel}/weightedfairshare.go"] = go
    replace[f"{repo}/{rel}/scenario_suite_test.go"] = f"{here}/scenario_suite_test.go.txt"
    json.dump({"Replace": replace}, open(f"{out}/{name}.json", "w"))
    r = subprocess.run(["nice", "-n", "15", "go", "test", "-count=1", "-overlay", f"{out}/{name}.json", "-run", "TestSuite", f"./{rel}"],
                       cwd=repo, env={**os.environ, "SUITE_OUT": tsv, "GOMAXPROCS": "3"}, capture_output=True, text=True)
    open(f"{out}/{name}.log", "w").write(r.stdout + r.stderr)
    if not os.path.getsize(tsv):
        sys.exit(r.stdout[-3000:] + r.stderr[-3000:])
    print(name, [l for l in r.stdout.splitlines() if l.startswith(("ok", "FAIL\t"))])

names = [n for n, _ in versions]
rows = {}
for n in names:
    for line in open(f"{out}/{n}.tsv"):
        sc, ck, on, val, lo, hi, verdict = line.rstrip("\n").split("\t")
        r = rows.setdefault((sc, ck, on), {"limit": "" if not lo else "shown only" if hi == "+Inf" else f"{lo} to {hi}"})
        r[n] = (val, verdict)


def fmt(v):
    try:
        x = float(v)
    except ValueError:
        return v
    return f"{x:.3f}" if abs(x) < 1 else f"{x:.2f}" if abs(x) < 10 else f"{x:.0f}"


md = ["Option on; bold is outside the limit. Shares are means over seeds, other values the worst seed.", "",
      "| case | measure | limit | " + " | ".join(names) + " | option off |", "|" + "---|" * (len(names) + 4)]
for (sc, ck, on), r in rows.items():
    if on == "true":
        off = rows[(sc, ck, "false")][names[0]][0]
        md.append(f"| {sc} | {ck} | {r['limit']} | " +
                  " | ".join(("**%s**" if r[n][1] == "FAIL" else "%s") % fmt(r[n][0]) for n in names) + f" | {fmt(off)} |")
md += ["", "Limits failed: " + ", ".join(f"{n} {sum(r[n][1] == 'FAIL' for r in rows.values())}" for n in names)]
order = [r for (_, ck, _), r in rows.items() if ck == "order"]
md.append(f"Option off, same pick order as {names[0]} ({len(order)} hashes): " +
          ", ".join(f"{n} {sum(r[n] == r[names[0]] for r in order)}" for n in names[1:]))
open(f"{out}/table.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))
