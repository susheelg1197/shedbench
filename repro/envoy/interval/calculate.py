"""Where does Envoy's limit settle when a backend gets x times slower than the baseline it learned? (gradient_controller.cc, v1.40.2; constant response times)
new = int(L*g + sqrt(L*g)), g = clamp(1.25/x, 0.5, 2), never below the floor. Five updates in a row at the floor start a new probe at once."""
from math import sqrt
def settle(x, floor=3, start=1000):
    g = max(.5, min(2, 1.25 / x)); L = start
    for _ in range(500): L = max(floor, min(1000, int(L * g + sqrt(L * g))))
    return L
def erlang(a, c):                       # share refused with Poisson arrivals, a requests wanted at once, c allowed
    b = 1.0
    for k in range(1, c + 1): b = a * b / (k + a * b)
    return b
if __name__ == "__main__":
    print("35% of 64 workers busy before (22.4 requests in flight). Refused until the next probe:")
    print("slowdown  floor 3: limit, refused, early probe | floor 51: limit, refused, early probe")
    for x in (1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, 2.05, 2.1, 2.5, 3.0):
        r = [(L, 100 * erlang(22.4 * x, L), "yes" if L == f else "no") for f in (3, 51) for L in [settle(x, f)]]
        print(f"{x:8.2f}  " + " | ".join(f"{a:4d} {b:5.1f}% {c:>3s}" for a, b, c in r))
