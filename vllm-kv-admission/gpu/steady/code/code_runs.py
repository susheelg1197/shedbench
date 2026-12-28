"""Code-like bursts: does a watermark do harm where little is ever stopped? Runs inside the steady-arrival notebook (uses its helpers)."""


def code_jobs(windows):
    """Two rounds, one engine per setting in each; the second round reverses the order of settings and of windows."""
    s, jobs = ["default", "wm0.02", "wm0.05"], []
    for rnd in (1, 2):
        for i, x in enumerate(s if rnd == 1 else s[::-1]):
            ks = list(windows)[::1 if rnd == 1 else -1]
            jobs.append(dict(phase="code", setting=x, rep=f"code{rnd}", order=i,
                             cells=[dict(work="code", load=f"burst{rnd}", seed=int(k), requests=[[p, o, o] for p, o in windows[k]]) for k in ks]))
    return jobs


def code_run(windows):
    t = time.time()
    for job in code_jobs(windows):
        if not run_engine(job):
            log("skipped after two tries:", job["setting"], job["rep"])
        save(download=False)
    save(download=True)
    done("code", t)
    have = {analyze.key(r) for r in analyze.load(RESULTS) if analyze.usable(r) and r["cancelled"] == 0}
    want = [(j["phase"], j["setting"], c["work"], c["load"], c["seed"]) for j in code_jobs(windows) for c in j["cells"]]
    print("DONE with the code runs:", sum(k in have for k in want), "of", len(want), "usable")
