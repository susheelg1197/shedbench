"""The steady runs at 1.4 of capacity with prefix caching ON. Runs inside the steady-arrival notebook after its set-up cells
(it uses OUT, RESULTS, run_engine, save, log, analyze). bench.py is patched only while this runs, and put back afterwards.
Results go to results_caching.jsonl. A second call continues where the first one stopped."""
PATCH = [
    ("max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=False,", "max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=True,"),
    ("async_scheduling=False, prefix_caching=False,", "async_scheduling=False, prefix_caching=True,"),
    # every run starts with an empty cache, so only stopped requests can find blocks
    ("    gc.collect()\n    assert meter.pool", "    gc.collect()\n    assert llm.reset_prefix_cache(), 'the prefix cache was not emptied'\n    assert meter.pool"),
    # found blocks are not computed again, so the count may be below needed + lost, never above
    ("ledger_ok=meter.scheduled == needed + lost,", "ledger_ok=needed <= meter.scheduled <= needed + lost,"),
]


def patched(text):
    for a, b in PATCH:
        assert text.count(a) == 1, ("bench.py is not the expected version", a)
        text = text.replace(a, b)
    return text


def caching_jobs():
    s = ("default", "wm0.05", "wm0.02")
    return [dict(phase="caching", setting=s[(i + d) % 3], rep=d + 1, order=i,
                 cells=[dict(work=w, load="above", seed=d, place=k) for k, w in enumerate(("chat", "long"))])
            for d in range(3) for i in range(3)]


def caching_run():
    global RESULTS
    bench, old = OUT / "bench.py", RESULTS
    text = bench.read_text()
    try:
        bench.write_text(patched(text))
        RESULTS = OUT / "results_caching.jsonl"
        RESULTS.touch()
        for job in caching_jobs():
            if not run_engine(job):
                log("skipped after two tries:", job["setting"], job["rep"])
        rows = [r for r in analyze.load(RESULTS) if analyze.usable(r)]
        print("DONE with the caching runs:", len({analyze.key(r) for r in rows}), "of 18 usable")
    finally:
        bench.write_text(text)
        RESULTS = old
