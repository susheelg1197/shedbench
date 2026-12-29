"""The timed bursts of 128 requests again, now with prefix caching ON. Runs inside the steady-arrival notebook after its set-up cells
(it uses OUT, RESULTS, run_engine, save, log, analyze). bench.py is patched only while this runs, and put back afterwards.
Results go to results_bursts.jsonl. A second call continues where the first one stopped. BURST_CASES is set by the notebook cell."""
BURST_PATCH = [
    ("max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=False,", "max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=True,"),
    ("async_scheduling=False, prefix_caching=False,", "async_scheduling=False, prefix_caching=True,"),
    # every run starts with an empty cache, so only stopped requests can find blocks
    ("    gc.collect()\n    assert meter.pool", "    gc.collect()\n    assert llm.reset_prefix_cache(), 'the prefix cache was not emptied'\n    assert meter.pool"),
    # found blocks are not computed again, so the count may be below needed + lost, never above
    ("ledger_ok=meter.scheduled == needed + lost,", "ledger_ok=needed <= meter.scheduled <= needed + lost,"),
    # a burst takes up to 140 s; the length check stops after 120
    ('[x[2] for x in c["requests"]], 0, 0, 120', '[x[2] for x in c["requests"]], 0, 0, c.get("grace", 120)'),
]


def bursts_patched(text):
    for a, b in BURST_PATCH:
        assert text.count(a) == 1, ("bench.py is not the expected version", a)
        text = text.replace(a, b)
    return text


def bursts_jobs(n):
    """One engine start per setting and workload, so that one slow start does not touch both. Pass 2 is in the reverse order."""
    J = [(w, s) for w in ("chat", "long") for s in ("default", "wm0.05", "wm0.02")]
    return [dict(phase="bursts", setting=s, rep=f"{n}-{w}", order=i, cells=[dict(work=w, load=f"burst{n}", seed=c["seed"], place=k, grace=400, requests=c["requests"])
                                                                          for k, c in enumerate(x for x in BURST_CASES if x["work"] == w)]) for i, (w, s) in enumerate(J if n == 1 else J[::-1])]


def bursts_run(n):
    global RESULTS
    bench, old = OUT / "bench.py", RESULTS
    text = bench.read_text()
    try:
        bench.write_text(bursts_patched(text))
        RESULTS = OUT / "results_bursts.jsonl"
        RESULTS.touch()
        for job in bursts_jobs(n):
            if not run_engine(job, timeout=1500):
                log("skipped after two tries:", job["setting"], n)
        rows = [r for r in analyze.load(RESULTS) if analyze.usable(r) and r["load"] == f"burst{n}"]
        print(f"DONE with the bursts, pass {n}:", len({analyze.key(r) for r in rows}), "of 18 usable")
    finally:
        bench.write_text(text)
        RESULTS = old
