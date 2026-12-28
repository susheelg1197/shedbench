"""Five more chat repetitions at 1.4 of capacity. Runs inside the steady-arrival notebook, after its last cell (uses its helpers)."""
EXTRA = {"rep_of_seed": {3: 3, 4: 4, 6: 5, 7: 6, 8: 7}, "settings": ("default", "wm0.02", "wm0.05")}


def extra_jobs():
    """One engine start per run. The order of the settings rotates from seed to seed."""
    s, jobs = EXTRA["settings"], []
    for n, (seed, rep) in enumerate(EXTRA["rep_of_seed"].items()):
        for i in range(3):
            jobs.append(dict(phase="main", setting=s[(i + n) % 3], rep=rep, order=i, cells=[dict(work="chat", load="above", seed=seed, place=0)]))
    return jobs


def extra_run(windows):
    f = OUT / "chat_windows.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), **windows}))
    t = time.time()
    for n, job in enumerate(extra_jobs(), 1):
        if not run_engine(job):
            log("skipped after two tries:", job["setting"], job["cells"][0]["seed"])
        if n % 3 == 0:
            save(download=True)
    done("extra", t)
    have = {analyze.key(r) for r in analyze.load(RESULTS) if analyze.usable(r)}
    want = [("main", j["setting"], "chat", "above", j["cells"][0]["seed"]) for j in extra_jobs()]
    print("DONE with the extra runs:", sum(k in have for k in want), "of", len(want), "usable")
