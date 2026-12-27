"""Plan, resume, summary and verdicts. Pure Python, no GPU."""
import json, pathlib

SEEDS = (0, 1, 2)                       # one seed per repetition
WORKS = ("chat", "long")                # one session each; every comparison stays inside a workload
SETTINGS = ("default", "wm0.02", "wm0.05", "full")
LOADS = ("above", "near", "below")
SKIP = {("wm0.02", "below")}            # cut for time: at this load the CPU scheduler sees almost nothing for it to change
T95 = 4.303                             # two-sided 95% t value for three runs


def load(path):
    rows = []
    if pathlib.Path(path).exists():
        for line in open(path):
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass                       # a line cut off by a disconnect; that run is repeated
    return rows


def key(r):
    return (r["phase"], r["setting"], r["work"], r["load"], r["seed"])


def usable(r):
    """Exact answer lengths, the same number of stops as vLLM reports, and every computed token accounted for."""
    return r["lengths_ok"] and r["ledger_ok"] and r["preemptions_run"] == r["preemptions_vllm_metric"]


def plan(work, rep):
    """Four engine starts for one repetition. The order of the settings, and of the loads inside an engine, rotates."""
    jobs = []
    for i in range(len(SETTINGS)):
        s = SETTINGS[(i + rep) % len(SETTINGS)]
        w = [x for x in LOADS if (s, x) not in SKIP]
        k = (rep + SETTINGS.index(s)) % len(w)
        jobs.append(dict(phase="main", setting=s, rep=rep, order=i, cells=[dict(work=work, load=x, seed=SEEDS[rep], place=j) for j, x in enumerate(w[k:] + w[:k])]))
    return jobs


def wanted(work):
    return [(s, l, k) for l in LOADS for s in SETTINGS if (s, l) not in SKIP for k in SEEDS]


def missing(job, rows):
    have = {key(r) for r in rows if usable(r)}
    return [c for c in job["cells"] if (job["phase"], job["setting"], c["work"], c["load"], c["seed"]) not in have]


def main_rows(rows, work):
    """The last usable run of each cell."""
    return {(r["setting"], r["load"], r["seed"]): r for r in rows if r["phase"] == "main" and r["work"] == work and usable(r)}


def complete(rows, work):
    return set(wanted(work)) <= set(main_rows(rows, work))


def next_work(rows):
    """Chat first; long once chat is complete; None when both are."""
    return next((w for w in WORKS if not complete(rows, w)), None)


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def pairs(by, a, b, load, m, percent=True):
    """a against b on the same seed."""
    return [(100 * (by[a, load, k][m] / by[b, load, k][m] - 1) if percent else by[a, load, k][m] - by[b, load, k][m])
            for k in SEEDS if (a, load, k) in by and (b, load, k) in by]


def half(xs):
    """Half width of the 95% t-interval."""
    if len(xs) != 3:
        return None
    m = mean(xs)
    return T95 * (sum((x - m) ** 2 for x in xs) / 2) ** .5 / 3 ** .5


SHOW = ("offered_tok_per_s", "tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "ttft_censored", "arrived", "gap_p99", "pause_max", "pause_censored",
        "recomputed_tokens", "recomputed_pct", "preemptions", "waiting_start", "waiting_end", "running_mean")


def table(rows, work):
    by, out = main_rows(rows, work), {}
    for l in ("below", "near", "above"):
        for s in SETTINGS:
            rs = [by[s, l, k] for k in SEEDS if (s, l, k) in by]
            if rs:
                d = pairs(by, s, "default", l, "tok_per_s")
                out[f"{l} {s}"] = dict(runs=len(rs), vs_default=d, vs_default_half=half(d), ttft_diff=pairs(by, s, "default", l, "ttft_mean", False),
                                       **{m: mean([r[m] for r in rs]) for m in SHOW}, each={m: [r[m] for r in rs] for m in ("tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "gap_p99", "pause_max")})
    return out


def show(t):
    f = lambda xs: " ".join(f"{x:+.1f}" for x in xs) or "-"
    out = ["| Load, setting | Runs | Offered | Served tok/s | vs default, % (each run) | 95% | First token mean / p50 / p99, s | Mean vs default, s | Gap p99, ms | Longest pause, s | Thrown away: tokens, % | Queue at start > end |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in t.items():
        late, stuck = "≥" if r["ttft_censored"] else "", "≥" if r["pause_censored"] else ""
        h = f"±{r['vs_default_half']:.1f}" if r["vs_default_half"] is not None and not k.endswith("default") else "-"
        out.append(f"| {k} | {r['runs']} | {r['offered_tok_per_s']:.0f} | {r['tok_per_s']:.0f} | {'-' if k.endswith('default') else f(r['vs_default'])} | {h} | {late}{r['ttft_mean']:.1f} / {r['ttft_p50']:.1f} / {late}{r['ttft_p99']:.1f} "
                   f"| {'-' if k.endswith('default') else f(r['ttft_diff'])} | {1000 * r['gap_p99']:.0f} | {stuck}{r['pause_max']:.1f} | {r['recomputed_tokens']:.0f}, {r['recomputed_pct']:.1f}% | {r['waiting_start']:.0f} > {r['waiting_end']:.0f} |")
    return "\n".join(out) + "\n\n≥ marks a lower bound: some first tokens or pauses were still open when the run ended."


def notes(rows, work):
    """Things a reader must know before trusting the pairs."""
    rs, out = [r for r in rows if r["phase"] == "main" and r["work"] == work and usable(r)], []
    for k in SEEDS:
        cards = {r["machine"] for r in rs if r["seed"] == k}
        if len(cards) > 1:
            out.append(f"repetition {k + 1} was measured on {len(cards)} different cards, so its pairs also contain the difference between the cards")
    probe = [r["env"]["probe_s"] for r in rs]
    if probe:
        out.append(f"speed check at each engine start: {min(probe):.2f} to {max(probe):.2f} s for the same work ({100 * (max(probe) / min(probe) - 1):.1f}% spread)")
        out.append(f"a request waited {1000 * mean([r['handover_mean'] for r in rs]):.0f} ms on average, at most {1000 * max(r['handover_max'] for r in rs):.0f} ms, for the running step to end before it was handed over; this is part of the first-token time")
    bad = [r for r in rows if r["phase"] == "main" and r["work"] == work and not usable(r)]
    if bad:
        out.append(f"{len(bad)} runs failed a check and are not used")
    return out


def verdicts(rows, work):
    """The rules written in PREDICTIONS.md. Judged only when a workload is complete."""
    by = main_rows(rows, work)
    if not complete(rows, work):
        return {"status": f"INCOMPLETE: {len(set(by) & set(wanted(work)))} of {len(wanted(work))} runs of {work} are done; no prediction is judged"}
    word = lambda ok: "HELD" if ok else "MISSED"
    nums = lambda xs, u="%": " ".join(f"{x:+.1f}" for x in xs) + u
    P = lambda a, b, l, m="tok_per_s", percent=True: pairs(by, a, b, l, m, percent)
    M = lambda s, l, m: mean([by[s, l, k][m] for k in SEEDS])
    wm, out = "wm0.05", {}

    def rule(name, ok, seen):
        out[name] = f"{word(ok)} ({seen})"
    grew = [by["default", "above", k]["waiting_end"] - by["default", "above", k]["waiting_start"] for k in SEEDS]
    rule("S1a the default's queue grows by 10 or more in every run above saturation", min(grew) >= 10, nums(grew, ""))
    q = M("default", "near", "waiting_end")
    rule("S1b the default's queue at the end of the window is at most 5 near saturation", q <= 5, f"{q:.1f}")
    x = P(wm, "default", "below"); rule("S2 below: watermark 5% within 1% of the default, served tokens", abs(mean(x)) <= 1, nums(x))
    x = P(wm, "default", "below", "ttft_mean", False); rule("S3 below: watermark 5% does not improve the mean first token by 0.2 s", mean(x) > -0.2, nums(x, " s"))
    x = P(wm, "default", "near"); rule("S4 near: watermark 5% within 3% of the default, served tokens", abs(mean(x)) <= 3, nums(x))
    x = P(wm, "default", "near", "pause_max", False); rule("S5 near: watermark 5% has a shorter longest pause", mean(x) < 0, nums(x, " s"))
    x = P(wm, "default", "above"); rule("S6 above: watermark 5% faster than the default in every run", min(x) > 0, nums(x))
    rule("S7 above: watermark 5% at least 4% faster on average", mean(x) >= 4, f"{mean(x):+.1f}%")
    x = P("wm0.02", wm, "above"); rule("S8 above: watermark 2% within 2% of 5%", abs(mean(x)) <= 2, nums(x))
    x = P("full", "default", "above")
    rule("S9 above: full reservation " + ("faster" if work == "chat" else "slower") + " than the default", mean(x) > 0 if work == "chat" else mean(x) < 0, nums(x))
    x = P("full", wm, "above"); rule("S10 above: full reservation slower than watermark 5%", mean(x) < 0, nums(x))
    if work == "long":
        x = P("full", "default", "near", "ttft_mean", False); rule("S11 near: full reservation's mean first token at least 1 s later than the default's", mean(x) >= 1, nums(x, " s"))
    else:
        x = P(wm, "default", "below", "ttft_p99", False); rule("S12 below: watermark 5% has a later p99 first token than the default", mean(x) > 0, nums(x, " s"))
    if min(grew) < 10:                      # the top load did not overload the default
        for name in out:
            if name.split()[0] in ("S6", "S7", "S8", "S9", "S10"):
                out[name] = "NOT JUDGED" + out[name][out[name].index(" ("):]
    return out
