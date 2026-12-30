"""python3 make_results.py JUDGED.txt RUN_ID: prints the tables of RESULTS.md from judge.py's output. Every run is shown as a range, nothing is averaged away."""
import re, sys
J = open(sys.argv[1]).read(); S, H = {}, {}
for n, d, lim, ref, pr, le, ov, lost in re.findall(r"^(\S+)\s+(\S+)\s+limit\s+(\d+)\s+refused\s+([\d.]+)%\s+probe\s+(-?[\d.]+) s\s+learned\s+(-?[\d.]+) s\s+over by\s+(\d+) s\s+lost\s+([\d.]+) s", J, re.M):
    S.setdefault(n, []).append((int(lim), float(ref), float(pr), float(le), int(ov), float(lost)))
for n, rest in re.findall(r"^(\S+)\s+mean\s+[\d.]+%\s+(.*)$", J, re.M): H[n] = [float(x) for x in rest.split()]
def rg(v, f="{:.0f}"):
    a, b = f.format(min(v)), f.format(max(v)); return a if a == b else f"{a} to {b}"
def pair(n):
    k, s = n.split("_"); r = k[0] == "r"; k = k[1:] if r else k
    return k, r, int(s)
print("| Calls take | Response times | Settings | Interval | Runs | Refusals over after | Seconds of traffic lost in 300 s |\n|---|---|---|---|---|---|---|")
for n in sorted(S, key=lambda n: (pair(n)[1], pair(n)[0][1:], pair(n)[0][0], pair(n)[2])):
    k, r, s = pair(n); v = S[n]
    print(f"| {int(k[1:])/10} times as long | {'all equal' if k[0] == 'c' else 'recorded'} | {'both lower limits 51, 500 samples, p90' if r else 'defaults'} | {s} s | {len(v)} | {rg([x[4] for x in v])} s | {rg([x[5] for x in v])} |")
print("\n| Service | Settings | 60 s: refused in each run | 300 s: refused in each run |\n|---|---|---|---|")
for k, r in sorted({pair(n)[:2] for n in H}, key=lambda x: (x[1], x[0])):
    c = [", ".join(f"{x:.2f}%" for x in H[f"{'r' if r else ''}{k}_{s}"]) for s in (60, 300)]
    print(f"| {k} | {'both lower limits 51, 500 samples, p90' if r else 'defaults'} | {c[0]} | {c[1]} |")
print(f"\nRun {sys.argv[2]}. " + J.splitlines()[0]); print([l for l in J.splitlines() if l.startswith("I1 ")][0])
