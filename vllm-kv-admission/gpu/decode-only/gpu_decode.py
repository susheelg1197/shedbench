"""Bursts of 128 chat requests on a decode-only server: vLLM's DecodeBenchConnector delivers every prompt ready-made, once (PLAN.md).
Runs inside the steady-arrival notebook after its set-up cells (it uses OUT, RESULTS, run_engine, save, log, analyze). bench.py is patched only
while this runs, and put back afterwards. Results go to results_decode.jsonl. A second call continues where the first one stopped."""
DECODE_PATCH = [
    ("max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=False,", "max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=False, kv_transfer_config={'kv_connector': 'DecodeBenchConnector', 'kv_role': 'kv_both'},"),
    ("scheduler=type(sched).__name__)", "scheduler=type(sched).__name__, connector=type(sched.connector).__name__)"),
    ("async_scheduling=False, prefix_caching=False,", "async_scheduling=False, prefix_caching=False, connector='DecodeBenchConnector',"),
    # a delivered prompt costs one token instead of its whole length
    ("sum(reqs[k][1] + reqs[k][2] - 1 for k in lens)", "sum(reqs[k][2] for k in lens)"),
    # a burst takes up to 140 s; the length check stops after 120
    ('[x[2] for x in c["requests"]], 0, 0, 120', '[x[2] for x in c["requests"]], 0, 0, c.get("grace", 120)'),
]


def decode_patched(text):
    for a, b in DECODE_PATCH:
        assert text.count(a) == 1, ("bench.py is not the expected version", a)
        text = text.replace(a, b)
    return text


def decode_jobs():
    """Two passes; the second in the reverse order. One engine per setting and pass, three request sets in each."""
    chat = [x for x in DECODE_CASES if x["work"] == "chat"]
    return [dict(phase="decode", setting=s, rep=f"{n}-chat", order=i, cells=[dict(work="chat", load=f"decode{n}", seed=c["seed"], place=k, grace=400, requests=c["requests"]) for k, c in enumerate(chat)])
            for n, S_ in ((1, ("default", "wm0.05")), (2, ("wm0.05", "default"))) for i, s in enumerate(S_)]


def decode_run():
    global RESULTS
    bench, old = OUT / "bench.py", RESULTS
    text = bench.read_text()
    try:
        bench.write_text(decode_patched(text))
        RESULTS = OUT / "results_decode.jsonl"
        RESULTS.touch()
        for job in decode_jobs():
            if not run_engine(job, timeout=1500):
                log("skipped after two tries:", job["setting"], job["rep"])
        rows = [r for r in analyze.load(RESULTS) if analyze.usable(r)]
        print("DONE with the decode-only bursts:", len({analyze.key(r) for r in rows}), "of 12 usable")
    finally:
        bench.write_text(text)
        RESULTS = old
