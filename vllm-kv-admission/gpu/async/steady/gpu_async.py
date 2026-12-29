"""The steady runs at 1.4 of capacity with vLLM's defaults for this card: prefix caching and asynchronous scheduling on, blocks of
64 tokens, 2,048 tokens per step; the cache holds the same 32,768 tokens. Runs inside the steady-arrival
notebook after its set-up cells (it uses OUT, RESULTS, run_engine, save, log, analyze). bench.py is patched only while this runs, and
put back afterwards. Results go to results_async.jsonl. A second call continues where the first one stopped."""
PATCH = [
    ("MAX_SEQS, MAX_BATCH = 16, 2048, 4096, 256, 8192", "MAX_SEQS, MAX_BATCH = 64, 512, 4096, 256, 2048"),
    ("max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=False,", "max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=True,"),
    ("        async_scheduling=False, gpu_memory_utilization", "        async_scheduling=True, gpu_memory_utilization"),
    ("async_scheduling=False, prefix_caching=False,", "async_scheduling=True, prefix_caching=True,"),
    # every run starts with an empty cache and no step in flight, so only stopped requests can find blocks
    ("    gc.collect()\n    assert meter.pool", "    gc.collect()\n    drain(llm)\n    assert llm.reset_prefix_cache(), 'the prefix cache was not emptied'\n    assert meter.pool"),
    ("def metric(llm, name):", "def drain(llm):\n    core = llm.llm_engine.engine_core.engine_core\n    for _ in range(20):\n        if not core.batch_queue:\n            return\n        llm.llm_engine.step()\n    raise AssertionError('a step stayed in flight')\n\n\ndef metric(llm, name):"),
    # a request stopped with a step in flight loses that step's token: count only the tokens that the request keeps
    ("            r = update(sched_out, model_out, *a, **k)\n", "            had = {i: (q, q.num_output_tokens) for i in model_out.req_ids if (q := sched.requests.get(i)) is not None}\n            r = update(sched_out, model_out, *a, **k)\n"),
    ("                if len(toks) and rid in self.ids:", "                if rid in had and had[rid][0].num_output_tokens > had[rid][1] and rid in self.ids:"),
    # found blocks are not computed again, so the count may be below needed + lost, never above
    ("ledger_ok=meter.scheduled == needed + lost,", "ledger_ok=needed <= meter.scheduled <= needed + lost,"),
]


def patched(text):
    for a, b in PATCH:
        assert text.count(a) == 1, ("bench.py is not the expected version", a)
        text = text.replace(a, b)
    return text


def async_jobs():
    s = ("default", "wm0.02")
    return [dict(phase="async", setting=s[(i + d) % 2], rep=d + 1, order=i,
                 cells=[dict(work=w, load="above", seed=d, place=k) for k, w in enumerate(("chat", "long"))])
            for d in range(3) for i in range(2)]


def async_run():
    global RESULTS
    bench, old = OUT / "bench.py", RESULTS
    text = bench.read_text()
    try:
        bench.write_text(patched(text))
        RESULTS = OUT / "results_async.jsonl"
        RESULTS.touch()
        for job in async_jobs():
            if not run_engine(job):
                log("skipped after two tries:", job["setting"], job["rep"])
        rows = [r for r in analyze.load(RESULTS) if analyze.usable(r)]
        print("DONE with the runs as vLLM ships:", len({analyze.key(r) for r in rows}), "of 12 usable")
    finally:
        bench.write_text(text)
        RESULTS = old
