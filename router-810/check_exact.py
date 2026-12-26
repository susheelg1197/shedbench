"""Exhaustive small-case check of the statements in RESULTS.md. Standard library only.

A trace is any sequence of events: local dispatch (+l), local completion (-l),
foreign arrival (+f), foreign departure (-f). Local completions may hit a request
sent before or after the sample (-o / -y). The scrape start, the gauge read and
the receipt are placed at every possible position start <= read <= receipt.
Ledger and worker see each event at the same time (no network lag); the lag case
is checked separately at the end.
"""
import itertools
import sys


def run(maxlen=6):
    stats = dict(traces=0, placements=0, instant=0)
    rfc_max_excess = 0
    tight_hi = tight_lo = 0
    base_err = {"start": [0, 0], "receipt": [0, 0]}
    for L0, F0 in itertools.product(range(3), range(3)):
        for n in range(maxlen + 1):
            for ev in itertools.product(("+l", "-l", "+f", "-f"), repeat=n):
                L, F = [L0], [F0]
                D, R = [0], [0]
                ok = True
                for e in ev:
                    l, f = L[-1], F[-1]
                    if e == "+l": l += 1
                    elif e == "-l": l -= 1
                    elif e == "+f": f += 1
                    else: f -= 1
                    if l < 0 or f < 0:
                        ok = False
                        break
                    L.append(l); F.append(f)
                    D.append(D[-1] + (e == "+l")); R.append(R[-1] + (e == "-l"))
                if not ok:
                    continue
                stats["traces"] += 1
                l, f = L[-1], F[-1]
                N = l + f
                for s in range(n + 1):
                    # instantaneous sample at s
                    stats["instant"] += 1
                    E = L[s] + F[s]
                    rfc = max(l, E + max(0, l - L[s]))
                    net = max(l, E + l - L[s])
                    sep = E + (D[-1] - D[s]) - (R[-1] - R[s])
                    drift = F[s] - f
                    assert net == E + l - L[s] == sep, "net == separate counters"
                    assert net - N == drift, "net error is foreign drift only"
                    assert rfc - N == drift + max(0, L[s] - l), "RFC error"
                    assert rfc >= E
                    if F0 == 0 and "+f" not in ev:
                        assert net == N and rfc == max(l, L[s])
                    rfc_max_excess = max(rfc_max_excess, rfc - net)
                    # live-dispatch rule: completions since s split into old/new every possible way
                    a, c = D[-1] - D[s], R[-1] - R[s]
                    for c_new in range(0, min(a, c) + 1):
                        c_old = c - c_new
                        if c_old > L[s]:
                            continue
                        post = E + a - c_new
                        assert post - N == drift + c_old
                        assert net <= rfc <= post, "ordering"
                    for r in range(s, n + 1):
                        lo, hi = min(L[s:r + 1]), max(L[s:r + 1])
                        seen = set()
                        for t in range(s, r + 1):  # true read point
                            stats["placements"] += 1
                            E = L[t] + F[t]
                            drift = F[t] - f
                            up, dn = E + l - lo, E + l - hi
                            assert dn <= N + drift <= up
                            seen.add(L[t])
                            cnt = E + (D[-1] - D[s]) - (R[-1] - R[r])
                            aw, cw = D[r] - D[s], R[r] - R[s]
                            assert 0 <= cnt - N - drift <= aw + cw, "counter bound"
                            assert up <= cnt, "min form is never looser"
                            for name, p in (("start", s), ("receipt", r)):
                                err = E + l - L[p] - N - drift
                                assert -max(aw, cw) <= err <= max(aw, cw)
                                b = base_err[name]
                                b[0], b[1] = min(b[0], err), max(b[1], err)
                        assert lo in seen and hi in seen  # both ends attained: bound is tight
                        tight_hi += 1; tight_lo += 1
    return stats, rfc_max_excess, base_err


def lag(maxlen=8):
    """Two requests, foreign load constant. Per request: ledger dispatch d, worker
    arrival a, worker release w, ledger completion c, d<=a<=w<=c. Checks the grace:
    counting dispatches since t0-g and completions since t2+g never undercounts
    if a-d <= g and c-w <= g; and that without grace it can."""
    no_grace_low = 0
    cases = 0
    T = maxlen
    reqs = [(d, a, w, c) for d in range(T) for a in range(d, T) for w in range(a, T)
            for c in range(w, T + 1)]
    for g in (0, 1, 2):
        rs = [q for q in reqs if q[1] - q[0] <= g and q[3] - q[2] <= g]
        for q1, q2 in itertools.combinations_with_replacement(rs, 2):
            for t0 in range(T):
                for t1 in range(t0, min(T, t0 + 3)):
                    for t2 in range(t1, min(T, t0 + 3)):
                        now = T
                        E = sum(q[1] <= t1 < q[2] for q in (q1, q2))
                        # ledger truth at now: sent and not yet reported finished
                        N = sum(q[0] <= now < q[3] for q in (q1, q2))
                        def est(g_):
                            return (E + sum(t0 - g_ < q[0] <= now for q in (q1, q2))
                                    - sum(t2 + g_ < q[3] <= now for q in (q1, q2)))
                        cases += 1
                        assert est(g) >= N
                        if g and est(0) < N:
                            no_grace_low += 1
    return cases, no_grace_low


def fleet(kmax=4, rmax=3):
    """Every reachable state of R routers that all hold one instantaneous sample E and
    no newer one, no direct traffic. Returns the number of states visited."""
    seen_total = 0
    for R in range(1, rmax + 1):
        for K in range(1, kmax + 1):
            for base in itertools.product(range(K + 1), repeat=R):
                E = sum(base)
                if E > K:
                    continue
                for rule in ("rfc", "net", "share"):
                    def est(i, l):
                        d = l - base[i]
                        g = {"rfc": max(0, d), "net": d, "share": R * d if d > 0 else d}[rule]
                        return max(l, E + g)
                    seen, todo, worst = {base}, [base], E
                    while todo:
                        s = todo.pop()
                        worst = max(worst, sum(s))
                        for i, l in enumerate(s):
                            nxt = []
                            if est(i, l) + 1 <= K:
                                nxt.append(l + 1)
                            if l > 0:
                                nxt.append(l - 1)
                            for v in nxt:
                                t = s[:i] + (v,) + s[i + 1:]
                                if t not in seen:
                                    seen.add(t); todo.append(t)
                    seen_total += len(seen)
                    if rule == "share":
                        assert worst <= K + R - 1  # rounding: each router may round up once
                    else:
                        assert worst == K + (R - 1) * (K - E), (rule, R, K, base, worst)
    return seen_total


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    s, ex, be = run(n)
    print(f"traces {s['traces']}, instant placements {s['instant']}, delayed placements {s['placements']}: all statements hold")
    print(f"largest RFC excess over net: {ex}")
    print("signed net with a single baseline, timing error range (min,max):", be)
    c, low = lag()
    print(f"lag cases {c}: with grace never low; without grace low in {low}")
    print(f"fleet states {fleet()}: overshoot bound (R-1)(K-E) reached exactly by rfc and net, at most R-1 for share")
