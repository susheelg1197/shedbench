"""One worker with a hard request limit, R routers, sampled occupancy. Standard library only.

A router holds a request in FIFO order until   estimate + 1 <= K   and   L + 1 <= K.
The worker refuses a request that arrives when K are present (refused = dropped, counted).
Truth for estimate error and unused slots: N = sum of all router ledgers + direct traffic.
Request times do not depend on batch size: this isolates the accounting question.
"""
import heapq
import math
import random
from collections import deque

# local     local ledger only
# rfc       max(L, E + max(0, L - L0))                       the RFC, section 4
# net       max(L, E + L - L0)                               the RFC without the inner clip
# netmin    max(L, E + L - min(L during the scrape))         net with a delay-safe baseline
# counters  max(L, E + sent since scrape start - finished since receipt)
# live      max(L, E + requests sent since the sample and still in flight)
# decay     L + max(0, E - L0) * exp(-age / tau)             foreign load, decayed
# share     counters, but own growth is multiplied by the number of routers
RULES = ("local", "rfc", "net", "netmin", "counters", "live", "decay", "share")


def draw(rng, dist):
    kind, mean = dist
    if kind == "exp":
        return rng.expovariate(1 / mean)
    if kind == "logn":          # coefficient of variation 1
        s2 = math.log(2.0)
        return rng.lognormvariate(math.log(mean) - s2 / 2, math.sqrt(s2))
    if kind == "heavy":         # coefficient of variation 3
        s2 = math.log(10.0)
        return rng.lognormvariate(math.log(mean) - s2 / 2, math.sqrt(s2))
    if kind == "bimodal":       # 90% short, 10% long, short = mean/4, long = 7.75 x mean
        return mean / 4 if rng.random() < 0.9 else 7.75 * mean
    raise ValueError(kind)


class Router:
    __slots__ = ("i", "q", "L", "D", "C", "E", "t_sample", "L_s", "L_r", "D_s", "C_r", "live",
                 "scr", "last_start", "probe_ev", "epoch", "sent", "waits", "expired",
                 "L_m", "m", "shut")

    def __init__(self, i):
        self.i = i
        self.q = deque()
        self.L = self.D = self.C = 0
        self.E = None
        self.t_sample = -1e9
        self.L_s = self.L_r = self.D_s = self.C_r = self.live = 0
        self.scr = None
        self.last_start = -1e9
        self.probe_ev = False
        self.L_m = self.m = 0
        self.shut = -1.0
        self.epoch = 0
        self.sent = 0
        self.waits = []
        self.expired = 0


def simulate(rule, K=64, R=1, load=0.95, dist=("exp", 4.0), poll=1.0, T=300.0, warm=30.0, seed=0,
             scrape=(0.010, 0.030), lost=0.0, fresh=None, maxwait=5.0, net_lag=0.002, step=0.025,
             direct=0.0, hold=None, baseline="receipt", grace=0.0, burst=None, tau=2.0,
             refusal_hold=0.25):
    """hold=(recheck, min_scrape_gap): the RFC's extra steps, one probe per recheck plus a
    coalesced refresh, applied when only the estimate blocks. refusal_hold: after a refusal the router
    sends nothing until a new sample arrives or this many seconds pass. burst=(n, at): burst scenario."""
    fresh = fresh if fresh is not None else max(2.0, 2 * poll)
    rng = random.Random(f"arr-{seed}-{R}-{load}-{dist}-{direct}")
    srng = random.Random(f"scr-{seed}-{R}-{poll}")
    ev, seq = [], 0

    def push(t, kind, a=None, b=None):
        nonlocal seq
        seq += 1
        heapq.heappush(ev, (t, seq, kind, a, b))

    lam = load * K / dist[1]
    if burst:
        n, at = burst
        for j in range(n):
            push(at + j * 1e-6, "arr", rng.randrange(R), draw(rng, dist))
    else:
        t = 0.0
        while True:
            t += rng.expovariate(lam)
            if t >= T:
                break
            who = -1 if rng.random() < direct else rng.randrange(R)
            push(t, "arr", who, draw(rng, dist))
    rs = [Router(i) for i in range(R)]
    for r in rs:
        push(srng.random() * poll, "poll", r)
    if not burst:
        t = warm
        while t < T:
            push(t, "obs"); t += 0.05

    n_worker = 0          # present at the worker, what the limit counts
    hist = deque([(0.0, 0)])   # occupancy changes, for the engine-step lag of the gauge
    N = 0                 # truth
    last = 0.0
    idle = 0.0            # integral of min(waiting, free)
    n_wait = 0
    sent = refused = done = 0
    busy = 0.0
    errs, eps = [], []
    ep_start = None       # since when someone waits although a slot is free

    def est(r, now):
        L = r.L
        if rule == "local" or r.E is None or now - r.t_sample > fresh:
            return L
        L0 = r.L_r if baseline == "receipt" else r.L_s
        E = r.E
        if rule == "rfc":
            return max(L, E + max(0, L - L0))
        if rule == "net":
            return max(L, E + L - L0)
        if rule == "netmin":
            return max(L, E + L - r.L_m)
        if rule == "counters":
            return max(L, E + (r.D - r.D_s) - (r.C - r.C_r))
        if rule == "live":
            return max(L, E + r.live)
        if rule == "decay":
            return L + max(0, E - L0) * math.exp(-(now - r.t_sample) / tau)
        if rule == "share":
            d = (r.D - r.D_s) - (r.C - r.C_r)
            return max(L, E + (R * d if d > 0 else d))
        raise ValueError(rule)

    def account(now):
        nonlocal last, idle, busy
        a, b = max(last, warm if not burst else 0.0), min(now, T)
        if b > a:
            idle += min(n_wait, max(0, K - N)) * (b - a)
            busy += min(N, K) * (b - a)
        last = now

    def episode(now):
        nonlocal ep_start
        cond = n_wait > 0 and N < K
        if cond and ep_start is None:
            ep_start = now
        elif not cond:
            ep_start = None

    def dispatch(r, now):
        nonlocal N, n_wait, sent, ep_start
        if ep_start is not None:          # the wait for a free slot ends here
            if ep_start >= warm or burst:
                eps.append(now - ep_start)
            ep_start = now
        t_arr, s = r.q.popleft()
        n_wait -= 1
        r.L += 1; r.D += 1; r.live += 1
        N += 1
        if t_arr >= warm or burst:
            r.waits.append(now - t_arr)
            sent += 1
            r.sent += 1
        push(now + net_lag, "reach", (r, r.epoch, t_arr), s)

    def expire(r, now):
        nonlocal n_wait
        while r.q and now - r.q[0][0] > maxwait:
            t_arr, _ = r.q.popleft()
            n_wait -= 1
            if t_arr >= warm:
                r.expired += 1

    def drain(r, now):
        expire(r, now)
        while r.q and now >= r.shut and r.L + 1 <= K and est(r, now) + 1 <= K:
            dispatch(r, now)
        if hold and r.q and r.L + 1 <= K and now >= r.shut:
            if not r.probe_ev:
                r.probe_ev = True
                push(now + hold[0], "probe", r)
            if r.scr is None and now - r.last_start >= hold[1]:
                begin(r, now)

    def begin(r, now):
        r.last_start = now
        d = scrape[0] + (scrape[1] - scrape[0]) * srng.random()
        r.scr = d
        r.m = r.L                # lowest ledger value seen while this scrape is open
        frac = srng.random()
        snap = (r.L, r.D)
        push(now + d * frac, "read", (r, snap), now + d)

    while ev:
        now, _, kind, a, b = heapq.heappop(ev)
        if now > T and (not burst or n_wait == 0 and N == 0):
            break
        account(now)
        if kind == "arr":
            if a == -1:       # direct traffic, no router
                if n_worker < K:
                    n_worker += 1; N += 1
                    hist.append((now, n_worker))
                    push(now + b, "direct_end")
            else:
                r = rs[a]
                r.q.append((now, b))
                n_wait += 1
                drain(r, now)
        elif kind == "direct_end":
            n_worker -= 1; N -= 1
            hist.append((now, n_worker))
        elif kind == "reach":
            r, ep, t_arr = a
            if n_worker >= K:
                if t_arr >= warm or burst:
                    refused += 1
                push(now + net_lag, "back", (r, ep, False), t_arr)
            else:
                n_worker += 1
                hist.append((now, n_worker))
                push(now + b, "end", (r, ep), t_arr)
        elif kind == "end":
            n_worker -= 1
            hist.append((now, n_worker))
            push(now + net_lag, "back", (a[0], a[1], True), b)
        elif kind == "back":
            r, ep, ok = a
            r.L -= 1; r.C += 1; N -= 1
            r.m = min(r.m, r.L)
            if ep == r.epoch:        # sent since the last sample: leaves the live set
                r.live -= 1
            if ok and now >= warm:
                done += 1
            if not ok and refusal_hold:
                r.shut = now + refusal_hold
                push(r.shut, "open", r)
            drain(r, now)
        elif kind == "poll":
            if a.scr is None:
                begin(a, now)
            push(now + poll, "poll", a)
        elif kind == "read":
            r, snap = a
            # the gauge shows the occupancy at the last engine step
            tg = math.floor(now / step) * step
            while len(hist) > 1 and hist[1][0] <= tg:
                hist.popleft()
            push(b, "recv", (r, snap), hist[0][1])
        elif kind == "recv":
            r, (Ls, Ds) = a
            r.scr = None
            if srng.random() >= lost:
                r.E = b
                r.t_sample = now
                r.L_s, r.D_s = Ls, Ds
                r.L_r, r.C_r = r.L, r.C
                r.L_m = r.m
                r.epoch += 1
                r.live = 0
                r.shut = -1.0
                drain(r, now)
        elif kind == "open":
            drain(a, now)
        elif kind == "probe":
            r = a
            r.probe_ev = False
            expire(r, now)
            if r.q and r.L + 1 <= K and now >= r.shut:
                if est(r, now) + 1 > K:
                    dispatch(r, now)     # one real queued request
                drain(r, now)
        elif kind == "obs":
            for r in rs:
                expire(r, now)
                drain(r, now)            # expiry of a sample also reopens the scope
                if r.E is not None and now - r.t_sample <= fresh:
                    errs.append(est(r, now) - N)
        episode(now)
    span = max(1e-9, T - warm)
    waits = sorted(w for r in rs for w in r.waits)
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0.0
    errs.sort(); eps.sort()
    exp_n = sum(r.expired for r in rs)
    out = dict(
        refused=100 * refused / max(1, sent),
        unused=100 * idle / (K * span),
        used=100 * busy / (K * span),
        served=done / span,
        wait50=q(waits, .5), wait99=q(waits, .99),
        gave_up=100 * exp_n / max(1, exp_n + sent),
        err05=q(errs, .05), err50=q(errs, .5), err95=q(errs, .95),
        mae=sum(map(abs, errs)) / max(1, len(errs)),
        gap=eps[-1] if eps else 0.0,
        fair=min(r.sent for r in rs) / max(1, max(r.sent for r in rs)),
    )
    if burst:
        out = dict(refused=refused, gap=eps[-1] if eps else 0.0,
                   cleared=max((w for r in rs for w in r.waits), default=0.0))
    return out
