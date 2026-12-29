"""Judge S1-S8 of DRIFT-PREDICTIONS.md. Usage: python3 drift_judge.py [drift.txt]"""
import math, sys
Phi = lambda x: .5 * (1 + math.erf(x / 2**.5))
phi = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)

def gain(sigma, k, q, window, start, s=.2, minutes=15, cap=1000):
    """Places gained in 15 minutes from `start`: the update rule and the long average, one update a second, 64 workers of 80 ms."""
    T = (window - 1) / 2
    e = math.sqrt(math.exp(sigma**2) - 1) / math.sqrt(64 / .08)  # relative noise of a window mean
    l = .6 * start
    b = s + 1 / T
    r = (math.sqrt(b * b + 4 * s * (k - 1) / T) - b) / 2
    L = (r * (l + q / (k - 1)) / s + l - q) / k if k > 1 else l - q * T / window
    seen = None
    for t in range(40000):
        d, u = l - k * L, l * e
        l = min(cap, l + s * (q - d * Phi(d / u) - u * phi(d / u)))  # mean of max(0, d + noise)
        L += (l - L) / (T + .5)
        if seen is None and l >= start:
            seen, base = t, l
        if seen is not None and t == seen + minutes * 60:
            return l - base

if __name__ == "__main__":
    rows = {}
    for line in open(sys.argv[1] if len(sys.argv) > 1 else "drift.txt"):
        f = line.strip().split(",")
        if f[0] == "dist":
            continue
        m = [float(x) for x in f[9:]]
        if float(f[7]) > 100 or f[8] != "0":
            print("DISCARDED:", ",".join(f[:9]))
            continue
        rows.setdefault((float(f[0][2:]), float(f[2]), int(f[4]), int(f[5])), []).append((m[9], m[24]))
    order = [(.25, 1, 4, 600), (.5, 1, 8, 600), (.5, 1, 4, 300), (.5, 1, 4, 150), (1, 1, 8, 600), (1, 1, 4, 150), (.5, 1.2, 4, 600), (.25, 1.5, 4, 600)]
    for i, key in enumerate(order, 1):
        got = rows.get(key)
        if not got:
            print(f"S{i}: no runs")
            continue
        start = sum(a for a, _ in got) / len(got) if i > 6 else (78 if i == 1 else 85)
        want, have = gain(*key, start), sum(b - a for a, b in got) / len(got)
        line = 15 if i > 5 else 10
        print(f"S{i} sigma {key[0]}, tolerance {key[1]}, allowance {key[2]}, window {key[3]}: calculated {want:.1f}, measured {have:.1f}"
              f" ({', '.join(f'{b-a:.1f}' for a, b in got)}), {100*(have/want-1):+.0f}%: {'holds' if abs(have/want-1) <= line/100 else 'FAILS'}")
