"""Steady arrivals: who arrives when, the loop that feeds an engine by the clock, the window rule and the metrics.

Pure Python, no vLLM and no GPU. The benchmark (real engine), the CPU prediction (vLLM's scheduler with a modelled clock)
and the self-test (fake engine) all run this same file.

THE WINDOW RULE, fixed before any run. Time 0 is the start of the arrival clock.
  [0, WARM)            warm-up, not measured
  [WARM, WARM+WINDOW)  measured
  after that           not measured; arrivals go on, so the load does not change while late first tokens and open pauses
                       of the window are waited for, at most GRACE seconds. Then everything left is cancelled.
Served tokens and thrown-away tokens count when they happen inside the window. First-token times belong to the requests that
ARRIVE in the window and run from the planned arrival. A pause belongs to the window in which it BEGINS. What is still open
at the end counts with the time it has waited so far (a lower bound) and is reported as "censored".
"""
import math, random

WARM = {"chat": 45, "long": 50}
WINDOW = 75
GRACE = 30
MAX_ANSWER = 2048
# Output tokens/s that the default can sustain. The burst runs bracket it: 492 (long) and 326 (chat) over the whole burst, which
# includes the tail; about 605 and 351 while requests were still waiting. vLLM's scheduler with a clock fitted to those runs
# levels off at about 550 and 340 under steady overload (cpu_clock.py).
CAPACITY = {"long": 550, "chat": 340}
LOADS = {"below": 0.85, "near": 1.0, "above": 1.4}


def lengths(work, seed, conv=None):
    """(prompt, answer) without end. Long: the distribution of the burst runs. Chat: trace windows in trace order."""
    if work == "chat":
        yield from (tuple(x) for x in conv[str(seed)])
        raise ValueError("the chat window is too short for this load")
    rng = random.Random(f"heavy-steady-{seed}")
    while True:
        yield rng.randint(410, 614), min(max(round(rng.lognormvariate(math.log(512) - 0.5, 1)), 1), MAX_ANSWER)


def arrivals(work, load, seed, conv=None, capacity=None, horizon=None):
    """[(time, prompt, answer)]: a Poisson process, given its number of arrivals.

    Requests are taken until their answers add up to load x capacity x horizon; exponential gaps are then scaled so that the
    next arrival would fall on the horizon. So each seed offers the planned load, and only the timing is random. The setting is
    not an argument: every setting gets the same list. All loads of a seed use the same requests and the same gaps before scaling.
    """
    horizon = horizon or WARM[work] + WINDOW + GRACE
    want = LOADS.get(load, load) * (capacity or CAPACITY[work]) * horizon
    rng, reqs, gaps, total = random.Random(f"gaps-{work}-{seed}"), [], [], 0
    for p, o in lengths(work, seed, conv):
        if total >= want:
            break
        reqs.append((p, o)); gaps.append(rng.expovariate(1)); total += o
    scale = horizon / (sum(gaps) + rng.expovariate(1))
    out, t = [], 0.0
    for (p, o), g in zip(reqs, gaps):
        t += g * scale
        out.append((t, p, o))
    return out


class Record:
    """What happened, in seconds since the start of the arrival clock."""
    def __init__(self):
        self.times = {}       # request -> time of each output token
        self.lost = []        # (time, tokens thrown away)
        self.steps = []       # (start, one-token requests, other tokens, waiting, running)
        self.submitted = {}   # request -> time it was handed to the engine
        self.finished = set()
        self.end = None

    def token(self, rid, t):
        self.times.setdefault(rid, []).append(t)


def drive(reqs, rec, submit, step, busy, now, sleep, warm, window=WINDOW, grace=GRACE):
    """Feed the engine by the clock. A request is handed over at the first step boundary after its arrival time.

    With window 0 there is nothing to measure: run until every request is done (used by the length check and the speed probe).
    """
    close, i, late = warm + window, 0, [k for k, r in enumerate(reqs) if warm <= r[0] < warm + window]
    while True:
        t = now()
        over = (t >= close and settled(reqs, rec, late, close)) if window else (i == len(reqs) and not busy())
        if over or t >= close + grace:
            break
        while i < len(reqs) and reqs[i][0] <= t:
            submit(i)
            rec.submitted[i] = now()
            i += 1
        if busy():
            step()
        else:
            sleep(max(0.0, min((reqs[i][0] if i < len(reqs) else close + grace) - now(), 0.05)))
    rec.end = now()
    return i


def settled(reqs, rec, late, close):
    """Has every request that arrived in the window begun to answer, and has every answer moved on since the window closed?"""
    return all(k in rec.times for k in late) and all(k in rec.finished or ts[-1] >= close for k, ts in rec.times.items())


def pct(xs, q):
    """Nearest rank."""
    xs = sorted(xs)
    return xs[max(0, math.ceil(q * len(xs)) - 1)] if xs else None


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def measure(reqs, rec, warm, window=WINDOW):
    a, b = warm, warm + window
    inside = lambda t: a <= t < b
    served = sum(inside(t) for ts in rec.times.values() for t in ts)
    late = [k for k, r in enumerate(reqs) if inside(r[0])]
    ttft = [(rec.times[k][0] if k in rec.times else rec.end) - reqs[k][0] for k in late]
    gaps, open_ = [], []
    for k, ts in rec.times.items():
        gaps += [y - x for x, y in zip(ts, ts[1:]) if inside(x)]
        if k not in rec.finished and inside(ts[-1]):
            open_.append(rec.end - ts[-1])
    steps = [s for s in rec.steps if inside(s[0])]
    lost = sum(n for t, n in rec.lost if inside(t))
    computed = sum(s[1] + s[2] for s in steps)
    handed = [rec.submitted[k] - reqs[k][0] for k in late if k in rec.submitted]

    def waiting(t):
        before = [s for s in rec.steps if s[0] < t]
        return before[-1][3] if before else 0
    return dict(
        tok_per_s=served / window, served_tokens=served, offered_tok_per_s=sum(reqs[k][2] for k in late) / window,
        arrived=len(late), ttft_mean=mean(ttft), ttft_p50=pct(ttft, .5), ttft_p99=pct(ttft, .99), ttft_max=max(ttft, default=None),
        ttft_censored=sum(k not in rec.times for k in late),
        gap_p50=pct(gaps, .5), gap_p99=pct(gaps, .99), gaps=len(gaps), pause_max=max(gaps + open_, default=None), pause_censored=len(open_),
        gaps_over_1s=sum(g > 1 for g in gaps + open_),
        preemptions=sum(inside(t) for t, _ in rec.lost), recomputed_tokens=lost, recomputed_pct=100 * lost / max(1, computed - lost),
        steps=len(steps), computed_tokens=computed, waiting_start=waiting(a), waiting_end=waiting(b),
        running_mean=mean([s[4] for s in steps]), idle_steps_pct=100 * mean([s[3] == 0 for s in steps]) if steps else None,
        handover_mean=mean(handed), handover_max=max(handed, default=None), end=rec.end)
