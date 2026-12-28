"""Judges A1-A7. usage: judge.py DIR   (DIR/<os>-az<n>/results-az<n>.txt)"""
import glob, os, re, sys
L = re.compile(r"^(F\d)_(\w+)\s+load [\d.]+\s+503\s+([\d.]+)%.*lag (\d+) ms"); C = {}; B = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "calculated.txt")):
    w = l.split()
    if len(w) == 6 and w[2:4] == ["3", "50"]: cur = w[0]; C[cur] = float(w[5])
    if l.startswith("   p90"): B[cur] = float(re.search(r"share of true: ([\d.]+)", l)[1])
F = sorted(C); assert len(F) == len(B) == 8
def rank(v): return [sum(y < x for y in v) + (sum(y == x for y in v) - 1) / 2 for x in v]
def corr(a, b):
    a, b = rank(a), rank(b); ma, mb = sum(a) / 8, sum(b) / 8
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = {}; lag = 0
    for f in glob.glob(f"{sys.argv[1]}/{o}-az?/results-az?.txt"):
        for l in open(f):
            if m := L.match(l): R[m[1], m[2]] = float(m[3]); lag = max(lag, int(m[4]))
    print(f"\n{o}: {len(R)} of 40, worst lag {lag} ms")
    if len(R) != 40: print("INCOMPLETE, not judged"); continue
    print("      def  calculated   docs   n500    rec    off")
    for f in F: print(f"  {f} {R[f,'def']:6.2f} {C[f]:8.2f} {R[f,'docs']:8.2f} {R[f,'n500']:6.2f} {R[f,'rec']:6.2f} {R[f,'off']:6.2f}")
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    g = lambda q: [R[f, q] for f in F]
    n = sum(abs(R[f, "def"] / C[f] - 1) <= .25 for f in F); say("A1", n >= 7, f"{n} of 8 within 25%")
    n = sum(x > 1 for x in g("docs")); say("A2", n >= 5 and sum(g("docs")) / 8 >= 2, f"{n} of 8 above 1%, mean {sum(g('docs')) / 8:.2f}")
    r = corr([B[f] for f in F], g("docs")); say("A3", r <= -.5, f"{r:.2f}")
    n = sum(x <= 1 for x in g("n500")); say("A4", n >= 6 and R["F7", "n500"] > 1, f"{n} of 8 at most 1%, F7 {R['F7', 'n500']}")
    n = sum(x <= .5 for x in g("rec")); say("A5", n >= 7, f"{n} of 8 at most 0.5%")
    say("A6", max(g("off")) == 0, max(g("off"))); say("A7", lag <= 300, lag)
