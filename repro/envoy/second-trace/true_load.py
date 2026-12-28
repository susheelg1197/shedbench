"""Is the server really below capacity when a trace is replayed in recorded order? No filter: 64 workers, first come first served,
Poisson arrivals at 70%, 930 s. Reports the share of requests that had to wait, the longest wait, and the peak load over 5 s."""
import heapq, json, random, sys
def run(v, ordered, seed, W=64, secs=930):
    r = random.Random(seed); m = sum(v) / len(v); n = len(v); i = r.randrange(n); t = 0; free = [0.0] * W; wait = 0; N = 0; mx = 0; work = [0.0] * (secs // 5 + 1)
    while True:
        t += r.expovariate(560)
        if t >= secs: break
        i = (i + 1) % n if ordered else r.randrange(n); s = .08 * v[i] / m; N += 1; work[int(t // 5)] += s
        a = heapq.heappop(free); b = max(a, t); w = b - t; wait += w > .001; mx = max(mx, w); heapq.heappush(free, b + s)
    return 100 * wait / N, mx, max(work) / (5 * W) * 100, 100 * sum(x > 5 * W for x in work) / len(work)
T = json.load(open(sys.argv[1])); keys = [k for k in T if len(sys.argv) < 3 or any(q in k for q in sys.argv[2].split(","))]
print("service                    | recorded order: waited %, longest wait s, peak 5 s load %, time over capacity % | independent: the same")
for k in keys:
    o = [run(T[k], True, s) for s in range(3)]; d = [run(T[k], False, s) for s in range(3)]; f = lambda R: "  ".join(f"{sum(x[j] for x in R)/3:7.2f}" for j in range(4))
    print(f"{k[:26]:26s} | {f(o)} | {f(d)}", flush=True)
