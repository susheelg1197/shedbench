"""Self-test without a GPU. usage: python selftest.py [VLLM_SRC ADMISSION_DIR]   (the optional part needs run.sh's environment)

1 arrivals  2 window rule and metrics on hand-made events  3 benchmark on the fake engine  4 plan, resume, table, verdicts
5 the notebook's own cells from start to end with the fake engine, including a crash and a new machine  6 vLLM's real scheduler
"""
import hashlib, json, math, os, pathlib, shutil, sys, tempfile, types, zipfile
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import analyze, steady as S
CONV = json.loads((HERE / "chat_windows.json").read_text())
near = lambda a, b, e=1e-9: abs(a - b) <= e


def t1():
    for w in analyze.WORKS:
        for k in analyze.SEEDS:
            H = S.WARM[w] + S.WINDOW + S.GRACE; first = {}
            for l, x in S.LOADS.items():
                a, b = S.arrivals(w, l, k, CONV), S.arrivals(w, l, k, CONV)
                assert a == b and all(p[0] < q[0] for p, q in zip(a, a[1:])) and 0 < a[0][0] and a[-1][0] < H
                want = x * S.CAPACITY[w] * H; got = sum(r[2] for r in a)
                assert want <= got < want + S.MAX_ANSWER, (w, l, k, got / want)
                assert all(1 <= r[2] <= S.MAX_ANSWER and r[1] + r[2] <= 4096 for r in a); first[l] = a
            m = len(first["below"]); assert [r[1:] for r in first["above"][:m]] == [r[1:] for r in first["below"]], "same requests at every load"
    old = json.loads((HERE / "../../../../llmserve/findings/vllm-kv-admission/conv_windows.json").read_text()) if (HERE / "../../../../llmserve").exists() else None
    if old: assert all(CONV[k][:256] == old[k] for k in old), "the chat windows continue the windows of the earlier rounds"
    # Is it Poisson? Gaps of many seeds: mean 1, variance 1 after scaling, and counts per second with variance close to the mean.
    g, c = [], []
    for k in range(300):
        a = [r[0] for r in S.arrivals("long", 1.0, k)]; d = [y - x for x, y in zip([0] + a, a)]; m = 155 / (len(a) + 1); g += [x / m for x in d]
        b = [0] * 155
        for x in a: b[int(x)] += 1
        c += b
    mean = lambda x: sum(x) / len(x); var = lambda x: mean([v * v for v in x]) - mean(x) ** 2
    assert abs(mean(g) - 1) < .02 and abs(var(g) - 1) < .06 and abs(var(c) / mean(c) - 1) < .06, (mean(g), var(g), var(c) / mean(c))
    assert abs(sum(x > 1 for x in g) / len(g) - math.exp(-1)) < .01
    assert [S.pct(range(1, 101), q) for q in (.5, .99, 1)] == [50, 99, 100] and S.pct([], .5) is None and S.pct([5], .99) == 5


def t2():
    # window [10, 20). Requests: 0 before, 1 inside, 2 inside and stopped, 3 inside and never answered, 4 after.
    reqs = [(5, 9, 3), (10, 9, 2), (12, 9, 3), (19.5, 9, 4), (20, 9, 1)]
    r = S.Record(); r.times = {0: [9.9, 10.0, 19.9], 1: [11.0, 11.5], 2: [13.0, 14.0], 4: [21.0]}; r.finished = {0, 1, 4}
    r.lost = [(9.0, 50), (14.5, 10), (20.0, 99)]; r.submitted = {0: 5, 1: 10.25, 2: 12.75, 3: 19.6, 4: 20}; r.end = 30.0
    r.steps = [(9, 1, 0, 3, 1), (10, 1, 9, 2, 2), (15, 2, 100, 0, 4), (20, 7, 7, 9, 9)]
    m = S.measure(reqs, r, 10, 10)
    assert m["served_tokens"] == 6 and near(m["tok_per_s"], .6) and near(m["offered_tok_per_s"], .9) and m["arrived"] == 3
    assert m["ttft_censored"] == 1 and near(m["ttft_mean"], (1 + 1 + 10.5) / 3) and near(m["ttft_p50"], 1) and near(m["ttft_p99"], 10.5)
    assert m["gaps"] == 3 and near(m["gap_p99"], 9.9) and near(m["pause_max"], 16) and m["pause_censored"] == 1, m   # 9.9 > 10.0 began before
    assert m["recomputed_tokens"] == 10 and m["preemptions"] == 1 and m["computed_tokens"] == 112 and near(m["recomputed_pct"], 1000 / 102)
    assert m["waiting_start"] == 3 and m["waiting_end"] == 0 and m["steps"] == 2 and near(m["running_mean"], 3) and near(m["idle_steps_pct"], 50)
    assert near(m["handover_mean"], (.25 + .75 + .1) / 3, 1e-9)

    class C:
        t = 0.0
    def go(reqs, need, warm, window, grace, dt=0.1):       # an engine that answers each request one after another
        c, rec, q = C(), S.Record(), []
        c.t = 0.0
        def step():
            c.t += dt; k = q[0]; rec.token(k, c.t)
            if len(rec.times[k]) == need: rec.finished.add(k); q.pop(0)
        def sleep(x): c.t += max(x, 1e-6)
        sent = S.drive(reqs, rec, q.append, step, lambda: bool(q), lambda: c.t, sleep, warm, window, grace); return rec, sent
    rec, sent = go([(1.0, 1, 2), (1.05, 1, 2), (3.5, 1, 2), (8, 1, 2)], 2, 2, 2, 5)
    assert all(rec.submitted[k] >= a for k, a in enumerate((1.0, 1.05, 3.5))) and rec.submitted[1] - 1.05 < .1 and sent == 3 and 4 <= rec.end < 4.11, "ends when the window is settled"
    rec, sent = go([(0.1 * i, 1, 9) for i in range(60)], 9, 2, 2, 1)
    assert 5 <= rec.end < 5.11 and sent >= 49 and len(rec.times) < sent, "overload: arrivals go on and the grace limit ends the run"
    rec, sent = go([(0.0, 1, 3)] * 4, 3, 0, 0, 60); assert len(rec.finished) == 4 and near(rec.end, 1.2, 1e-6), "window 0 runs to the end"


def fake_rows():
    import fake_engine; bench = fake_engine.install(); tmp = pathlib.Path(tempfile.mkdtemp()); (tmp / "t").mkdir(); out = {}
    for w in analyze.WORKS:
        for rep in range(3):
            for job in analyze.plan(w, rep): bench.main(dict(job, model="x", out=str(tmp / "r.jsonl"), traces=str(tmp / "t"), machine="A"))
    rows = analyze.load(tmp / "r.jsonl"); return tmp, rows


def t3(tmp, rows):
    assert len(rows) == 66 and all(analyze.usable(r) for r in rows)
    assert all(r["warm"] + r["window"] <= r["end"] <= r["warm"] + r["window"] + r["grace"] + 1 for r in rows)
    a = {}
    for r in rows: a.setdefault((r["work"], r["load"], r["seed"]), set()).add((r["planned"], round(r["offered_tok_per_s"], 6), r["arrived"]))
    assert all(len(v) == 1 for v in a.values()), "arrivals differ between settings"
    import gzip
    for w, l, k in a:
        t = [json.load(gzip.open(tmp / "t" / f"main-{w}-{l}-{s}-s{k}.json.gz"))["requests"] for s in analyze.SETTINGS if (s, l) not in analyze.SKIP]; assert all(x == t[0] for x in t)
    d = [r for r in rows if r["setting"] == "default" and r["load"] == "above"]
    assert all(r["preemptions_run"] and r["cancelled"] and r["recomputed_tokens"] for r in d) and all(r["preemptions_run"] == 0 for r in rows if r["setting"] == "full")
    import bench
    real = bench.steady.Record.token
    try:                                                    # do the checks fail when they should?
        n = [0]
        def lose(self, rid, t):
            n[0] += 1
            if n[0] != 5000: real(self, rid, t)
        bench.steady.Record.token = lose
        bench.main(dict(phase="main", setting="default", model="x", out=str(tmp / "bad.jsonl"), traces=str(tmp / "t"), cells=[dict(work="chat", load="near", seed=0)]))
    finally: bench.steady.Record.token = real
    b = analyze.load(tmp / "bad.jsonl"); assert len(b) == 1 and b[0]["wrong_lengths"] == 1 and not analyze.usable(b[0]), b[0]["wrong_lengths"]


def t4(rows):
    for w in analyze.WORKS:
        jobs = [j for rep in range(3) for j in analyze.plan(w, rep)]; cells = [(j["setting"], c["load"], c["seed"]) for j in jobs for c in j["cells"]]
        assert sorted(cells) == sorted(analyze.wanted(w)) and len(cells) == len(set(cells)) == 33
        assert len({tuple(j["setting"] for j in jobs if j["rep"] == r) for r in range(3)}) == 3
        assert all(len({j["order"] for j in jobs if j["setting"] == s}) == 3 for s in analyze.SETTINGS)
        assert len({j["cells"][0]["load"] for j in jobs}) == 3
        assert all(len({c["place"] for j in jobs if j["setting"] == s for c in j["cells"] if c["load"] == "above"}) >= 2 for s in analyze.SETTINGS)
    job = analyze.plan("chat", 1)[0]; have = [r for r in rows if r["work"] == "chat"]
    assert analyze.missing(job, []) == job["cells"] and analyze.missing(job, rows) == []
    bad = [dict(r, ledger_ok=False) if r["setting"] == job["setting"] and r["seed"] == 1 and r["load"] == "near" else r for r in have]
    assert [c["load"] for c in analyze.missing(job, bad)] == ["near"] and not analyze.complete(bad, "chat") and "INCOMPLETE" in analyze.verdicts(bad, "chat")["status"]
    assert analyze.next_work([]) == "chat" and analyze.next_work(have) == "long" and analyze.next_work(rows) is None
    f = pathlib.Path(tempfile.mkdtemp()) / "x"; f.write_text(json.dumps(have[0]) + '\n{"phase": "ma'); assert len(analyze.load(f)) == 1
    assert near(analyze.half([1, 2, 3]), 4.303 / 3 ** .5, 1e-9) and analyze.half([1, 2]) is None
    # Verdicts on made-up numbers: every rule must be able to hold and to miss.
    def made(w, good):
        V = dict(tok_per_s={"below": (100, 100, 100, 100), "near": (100, 101, 101, 99), "above": (100, 106, 106, 103 if w == "chat" else 92)},
                 ttft_mean={"near": (1, 1, 1, 3)}, ttft_p99={"below": (3, 3, 3.3, 3)}, pause_max={"near": (2, 1, 1, 1)}) if good else dict(
                 tok_per_s={"below": (100, 100, 102, 100), "near": (100, 101, 105, 99), "above": (100, 90, 99, 101 if w == "long" else 99.5)},
                 ttft_mean={"near": (1, 1, 1, 1.5), "below": (1, 1, .5, 1)}, ttft_p99={"below": (3, 3, 2, 3)}, pause_max={"near": (1, 1, 2, 1)})
        base = {m: 1.0 for m in analyze.SHOW}
        rs = []
        for s, l, k in analyze.wanted(w):
            r = dict(base, waiting_start=0, waiting_end=(30 if l == "above" else 0) if good else (30 if l == "above" else 9), phase="main", setting=s, work=w, load=l, seed=k,
                     lengths_ok=True, ledger_ok=True, preemptions_run=0, preemptions_vllm_metric=0, machine="A" if k else s, handover_mean=0, handover_max=0, env=dict(probe_s=1.0))
            for m, t in V.items():
                if l in t: r[m] = float(t[l][analyze.SETTINGS.index(s)])
            rs.append(r)
        return rs
    for w in analyze.WORKS:
        g, b = analyze.verdicts(made(w, True), w), analyze.verdicts(made(w, False), w)
        assert len(g) == 12 and all(v.startswith("HELD") for v in g.values()), g
        assert all(v.startswith("HELD" if k.startswith("S1a") else "MISSED") for k, v in b.items()), b
        flat = analyze.verdicts([dict(r, waiting_end=5) for r in made(w, True)], w)
        assert sum(v.startswith("NOT JUDGED (") for v in flat.values()) == 5 and [v for k, v in flat.items() if k.startswith("S1a")][0].startswith("MISSED")
        assert any("different cards" in x for x in analyze.notes(made(w, True), w))
    text = analyze.show(analyze.table(rows, "chat")); assert text.count("\n| ") == 11 and "None" not in text and "≥" in text


FAKE_SMI = '''#!/bin/sh
case "$*" in *uuid*) echo GPU-$FAKE_CARD;; *driver_version*) echo "$FAKE_GPU, 15360, 3, 580.82";; *) echo "50, 1590, 5000, 60, 0";; esac
'''


def t5():
    n = json.loads((HERE / "admission_gpu_steady.ipynb").read_text()); cells = ["".join(c["source"]) for c in n["cells"] if c["cell_type"] == "code"]
    for c in cells: compile(c, "cell", "exec")
    for f in ("steady.py", "bench.py", "analyze.py", "chat_windows.json"):
        assert sum(f"put('{f}'" in c and (HERE / f).read_text() in c for c in cells) == 1, f"{f} in the notebook is old: run build_steady.py"
    top = pathlib.Path(tempfile.mkdtemp()); (top / "bin").mkdir(); smi = top / "bin/nvidia-smi"; path = os.environ["PATH"]
    fake = top / "python"; fake.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE}/fake_engine.py" "$@"\n'); fake.chmod(0o755)
    shutil.disk_usage = lambda p: types.SimpleNamespace(free=50e9)          # this machine is not the Colab machine
    fsha = hashlib.sha256((HERE / "fake_engine.py").read_bytes()).hexdigest()

    def session(base, upto=None, env=None):
        base.mkdir(exist_ok=True); os.environ.update({"ADMISSION_BASE": str(base), "PYTHONDONTWRITEBYTECODE": "1", **(env or {})}); g = {"__name__": "__main__"}; err = None
        for m in ("analyze", "steady"): sys.modules.pop(m, None)
        keep = list(sys.path)
        try:
            for c in cells:
                title = c.split("\n", 1)[0]
                if upto and upto in title: break
                if any(x in title for x in ("Install vLLM", "Apply the PR", "Download the model")):     # the only cells not run here
                    g["S"]["done"].update(install=True, patch=True, model=True); g.update(PY=str(fake), MODEL_DIR="x", FILES={f: ["", fsha] for f in "abcd"}); continue
                exec(compile(c, title, "exec"), g)
        except g.get("Stop", ()) as e: err = str(e)
        finally: sys.path[:] = keep
        return g, err
    g, err = session(top / "nogpu", env={"PATH": "/usr/bin:/bin"}); assert err and err.startswith("no T4 GPU"), err
    smi.write_text(FAKE_SMI); smi.chmod(0o755); os.environ.update(PATH=f"{top}/bin:{path}", FAKE_CARD="one")
    g, err = session(top / "other", env={"FAKE_GPU": "Tesla P100"}); assert "no T4 GPU" in err and "P100" in err
    # Session 1: the engine dies in its second real run and leaves a cut-off line; the notebook must recover. Stop after repetition 1.
    a = top / "a"; g, err = session(a, upto="Repetition 2", env={"FAKE_GPU": "Tesla T4", "FAKE_DIE": str(top / "died")})
    rows = analyze.load(a / "admission_gpu_steady/results.jsonl"); z = a / "admission_gpu_steady/admission_gpu_steady_results.zip"
    assert err is None and (top / "died").exists() and g["WORK"] == "chat" and sum(r["phase"] == "main" for r in rows) == 11, (err, len(rows))
    # Session 2: a new machine, only the zip is carried over.
    b = top / "b"; b.mkdir(); shutil.copy(z, b / "admission_gpu_steady_results (1).zip"); g, err = session(b, env={"FAKE_CARD": "two"})
    rows = analyze.load(b / "admission_gpu_steady/results.jsonl"); assert err is None and analyze.complete(rows, "chat") and sum(r["phase"] == "main" for r in rows) == 33, err
    assert sum(r["phase"] == "gate" for r in rows) == 1 and len({r["machine"] for r in rows if r["phase"] == "main"}) == 2
    # Session 3: Run all again gives the other half.
    g, err = session(b); rows = analyze.load(b / "admission_gpu_steady/results.jsonl"); assert err is None and g["WORK"] == "long" and analyze.next_work(rows) is None
    text = (b / "admission_gpu_steady/summary.md").read_text(); assert "## chat" in text and "## long" in text and "INCOMPLETE" not in text
    names = zipfile.ZipFile(b / "admission_gpu_steady/admission_gpu_steady_results.zip").namelist()
    assert {"results.jsonl", "summary.md", "state.json", "run.log"} <= set(names) and sum(x.startswith("traces/main") for x in names) >= 55, len(names)
    os.environ["PATH"] = path; shutil.rmtree(top)


def t6(src, adm):
    """bench.one_run on vLLM's real Scheduler (fake model, virtual clock): the hooks, the cancel, the token balance and the replay."""
    sys.argv = [sys.argv[0], "steady", src, "-"]; sys.path.insert(0, adm)
    for k in [k for k in sys.modules if k.split(".")[0] in ("vllm", "torch", "transformers", "fake_engine", "bench")]: del sys.modules[k]
    import admission as A, bench, fake_engine, replay
    from vllm.v1.request import RequestStatus
    clock = fake_engine.Clock(); bench.time = clock
    bench.sampling = lambda o, cap, eos: types.SimpleNamespace(o=o, cap=cap)
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(A.BLOCK, A.sha256)
    for setting in analyze.SETTINGS:
        s = A.build(setting, 2048, 4096, False); live, seen = {}, []
        class E:
            k = 0
            def has_unfinished_requests(self): return bool(live)
            def add_request(self, rid, prompt, p):
                E.k += 1; full = f"{rid}-{E.k:08x}"; sp = A.SamplingParams(max_tokens=p.cap); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
                live[full] = (A.Request(full, prompt["prompt_token_ids"], sp, None, block_hasher=hasher), p.o); s.add_request(live[full][0]); return full
            def abort_request(self, ids, internal): s.finish_requests(ids, RequestStatus.FINISHED_ABORTED); [live.pop(i) for i in ids]
            def step(self):
                out = s.schedule(); ids = list(out.num_scheduled_tokens); toks = []
                for r in ids:
                    q, o = live[r]; toks.append([] if q.is_prefill_chunk else [A.EOS_TOKEN_ID if q.num_output_tokens + 1 == o else 7])
                made = sum(map(len, toks)); clock.t += .0154 + .0012 * made + .00029 * (out.total_num_scheduled_tokens - made) if ids else 1e-4
                s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
                done = [r for r in ids if live[r][0].is_finished()]
                return [types.SimpleNamespace(finished=True, request_id=r.rsplit("-", 1)[0], outputs=[types.SimpleNamespace(token_ids=list(live.pop(r)[0].output_token_ids), finish_reason="stop")]) for r in done]
        meter = bench.Meter(s); llm = types.SimpleNamespace(llm_engine=E(), get_metrics=lambda: [types.SimpleNamespace(name="vllm:num_preemptions", value=len(meter.rec.lost))])
        for load in ("above", "near"):                       # two runs in one engine: the first one's cancelled requests must be gone
            before = []; llm.get_metrics = lambda m=meter, b=before: [types.SimpleNamespace(name="vllm:num_preemptions", value=len(m.rec.lost) if b else (b.append(1) or 0))]
            r, tr = bench.one_run(llm, s, meter, 2, S.arrivals("chat", load, 1, CONV), "x", S.WARM["chat"], S.WINDOW, S.GRACE)
            assert r["lengths_ok"] and r["ledger_ok"] and r["preemptions_run"] == r["preemptions_vllm_metric"] and (r["cancelled"] > 0 or load == "near"), r
            tr = json.loads(json.dumps(tr)); n, first = replay.replay(A, tr, setting); assert first is None and n > 500, (n, first)
            k = max(tr["handed"], key=tr["handed"].get); late = dict(tr, handed=dict(tr["handed"], **{k: tr["handed"][k] - 40})); assert replay.replay(A, late, setting)[1] is not None
            assert not s.has_requests() and not s.requests; seen.append((round(r["tok_per_s"]), r["preemptions_run"], r["cancelled"]))
        print("   real scheduler,", setting, "(tok/s modelled, stops, cancelled):", *seen)


if __name__ == "__main__":
    import io, contextlib
    quiet = io.StringIO(); say = lambda x: print(x, flush=True)
    t1(); say("1 arrivals ok"); t2(); say("2 window rule and metrics ok")
    with contextlib.redirect_stdout(quiet): tmp, rows = fake_rows(); t3(tmp, rows)
    say("3 benchmark on the fake engine ok, 66 runs"); t4(rows); say("4 plan, resume, table and verdicts ok"); shutil.rmtree(tmp)
    with contextlib.redirect_stdout(quiet): t5()
    say("5 notebook cells ok: no GPU, wrong GPU, crash, new machine, both halves")
    if len(sys.argv) > 2: t6(*sys.argv[1:3]); say("6 vLLM's real scheduler ok")
    say("SELF-TEST PASSED")
