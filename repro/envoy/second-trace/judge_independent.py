"""Judges B1-B5. usage: judge_independent.py DIR   (DIR/<os>-azi<n>/results-azi<n>.txt)"""
import glob, os, re, sys
L = re.compile(r"^(F\d)_(\w+)\s+load [\d.]+\s+503\s+([\d.]+)%.*lag (\d+) ms"); C = {}; B = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "calculated.txt")):
    w = l.split()
    if len(w) == 6 and w[2:4] == ["3", "50"]: cur = w[0]; C[cur] = float(w[5])
    if l.startswith("   p90"): B[cur] = float(re.search(r"share of true: ([\d.]+)", l)[1])
F = sorted(C); assert len(F) == len(B) == 8
for o in ("ubuntu-24.04", "ubuntu-24.04-arm"):
    R = {}; lag = 0
    for f in glob.glob(f"{sys.argv[1]}/{o}-azi?/results-azi?.txt"):
        for l in open(f):
            if m := L.match(l): R[m[1], m[2]] = float(m[3]); lag = max(lag, int(m[4]))
    print(f"\n{o}: {len(R)} of 40, worst lag {lag} ms")
    if len(R) != 40: print("INCOMPLETE, not judged"); continue
    print("      def  calculated   docs   n500    rec    off")
    for f in F: print(f"  {f} {R[f,'def']:6.2f} {C[f]:8.2f} {R[f,'docs']:8.2f} {R[f,'n500']:6.2f} {R[f,'rec']:6.2f} {R[f,'off']:6.2f}")
    def say(k, ok, v): print(f"  {k} {'held  ' if ok else 'FAILED'} {v}")
    n = sum(abs(R[f, "def"] / C[f] - 1) <= .25 for f in F); say("B1", n >= 7, f"{n} of 8 within 25%")
    low = [f for f in F if f not in ("F1", "F6")]; a = min(R[f, "docs"] for f in low); b = max(R["F1", "docs"], R["F6", "docs"])
    say("B2", a > 1 and b < a, f"lowest of the six {a}, higher of F1 and F6 {b}")
    for k, q, x in (("B3", "n500", 1), ("B4", "rec", .5)):
        a = min(R["F7", q], R["F8", q]); b = max(R[f, q] for f in F if f not in ("F7", "F8")); say(k, a > x >= b, f"lower of F7 and F8 {a}, highest of the others {b}")
    say("B5", max(R[f, "off"] for f in F) == 0 and lag <= 300, lag)
