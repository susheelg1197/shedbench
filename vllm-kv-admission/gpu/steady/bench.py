"""One vLLM engine, one admission setting, several runs with steady arrivals. Usage: python bench.py job.json

Nothing in vLLM's decisions is changed. Three scheduler methods are wrapped only to count and to read the clock, as in the
earlier rounds. Requests enter through LLMEngine.add_request between two calls of LLMEngine.step (see steady.drive).
"""
import gc, gzip, hashlib, json, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steady

BLOCK, BLOCKS, MAX_LEN, MAX_SEQS, MAX_BATCH = 16, 2048, 4096, 256, 8192
SETTINGS = {"default": {}, "wm0.02": {"watermark": 0.02}, "wm0.05": {"watermark": 0.05}, "full": {"scheduler_reserve_full_lifecycle": True}}
CAPTURE = [1, 2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 56, 64, 80, 96, 128]


def sampling(out, cap, eos):
    """End at exactly `out` tokens while max_tokens stays `cap`: vLLM bans EOS until min_tokens, then the bias picks it."""
    from vllm import SamplingParams
    from vllm.sampling_params import RequestOutputKind
    return SamplingParams(temperature=0.0, max_tokens=cap, min_tokens=out - 1, logit_bias={eos: 100.0}, detokenize=False,
                          output_kind=RequestOutputKind.FINAL_ONLY)   # what LLM.generate sets


class Meter:
    def __init__(self, sched):
        self.pool = sched.kv_cache_manager.block_pool
        self.usable = self.pool.get_num_free_blocks()
        self.reset()
        schedule, update, preempt = sched.schedule, sched.update_from_output, sched._preempt_request

        def schedule_(*a, **k):
            t = time.perf_counter()
            out = schedule(*a, **k)
            if out.total_num_scheduled_tokens:
                n = list(out.num_scheduled_tokens.values())
                one = sum(1 for x in n if x == 1)
                self.rec.steps.append((t - self.t0, one, sum(n) - one, len(sched.waiting), len(sched.running)))
                self.scheduled += sum(n)
                self.peak = max(self.peak, 1 - self.pool.get_num_free_blocks() / self.usable)
            return out

        def update_(sched_out, model_out, *a, **k):
            r = update(sched_out, model_out, *a, **k)
            t = time.perf_counter() - self.t0
            for rid, toks in zip(model_out.req_ids, model_out.sampled_token_ids or []):
                if len(toks) and rid in self.ids:
                    self.rec.token(self.ids[rid], t)
            return r

        def preempt_(request, *a, **k):
            self.rec.lost.append((time.perf_counter() - self.t0, request.num_computed_tokens))
            return preempt(request, *a, **k)

        sched.schedule, sched.update_from_output, sched._preempt_request = schedule_, update_, preempt_

    def reset(self):
        self.rec, self.ids, self.scheduled, self.peak, self.t0 = steady.Record(), {}, 0, 0.0, time.perf_counter()


def metric(llm, name):
    return sum(m.value for m in llm.get_metrics() if m.name == name)


def one_run(llm, sched, meter, eos, reqs, seed, warm, window, grace, caps=None):
    """reqs: [(arrival time, prompt tokens, answer tokens)]. max_tokens is the exact answer length unless caps are given."""
    rng = random.Random(seed)
    prompts = [{"prompt_token_ids": [rng.randrange(1000, 100000) for _ in range(p)]} for _, p, _ in reqs]
    params = [sampling(o, caps[k] if caps else o, eos) for k, (_, _, o) in enumerate(reqs)]
    engine, lens, reasons, handed = llm.llm_engine, {}, {}, {}
    gc.collect()
    assert meter.pool.get_num_free_blocks() == meter.usable, "KV blocks still in use before the run"
    before = metric(llm, "vllm:num_preemptions")
    meter.reset()
    rec, t0 = meter.rec, meter.t0

    def submit(i):
        meter.ids[engine.add_request(str(i), prompts[i], params[i])] = i
        handed[i] = len(rec.steps)                                      # the CPU scheduler can replay the run from this

    def step():
        for o in engine.step():
            if o.finished:
                k = int(o.request_id)
                lens[k], reasons[k] = len(o.outputs[0].token_ids), str(o.outputs[0].finish_reason)
                rec.finished.add(k)

    sent = steady.drive(reqs, rec, submit, step, engine.has_unfinished_requests, lambda: time.perf_counter() - t0, time.sleep, warm, window, grace)
    left = {rid: k for rid, k in meter.ids.items() if k not in rec.finished}
    partly = sum(sched.requests[rid].num_computed_tokens for rid in left)
    preemptions = metric(llm, "vllm:num_preemptions") - before
    if left:                                                            # cancel what is still open, then let the engine forget it
        engine.abort_request(list(left), internal=True)
        for _ in range(20):
            if not sched.has_requests():
                break
            engine.step()
    assert meter.pool.get_num_free_blocks() == meter.usable, "KV blocks still in use after the cancel"
    wrong = [k for k, n in lens.items() if n != reqs[k][2] or len(rec.times[k]) != n]
    needed, lost = sum(reqs[k][1] + reqs[k][2] - 1 for k in lens) + partly, sum(n for _, n in rec.lost)
    row = steady.measure(reqs, rec, warm, window or rec.end)
    row.update(warm=warm, window=window, grace=grace, planned=len(reqs), sent=sent, completed=len(lens), cancelled=len(left),
               lengths_ok=not wrong, wrong_lengths=len(wrong), finish_reasons={r: list(reasons.values()).count(r) for r in set(reasons.values())},
               preemptions_run=len(rec.lost), preemptions_vllm_metric=preemptions, scheduled_tokens_run=meter.scheduled,
               ledger_ok=meter.scheduled == needed + lost, ledger_gap=meter.scheduled - needed - lost, peak_pool_pct=100 * meter.peak, steps_run=len(rec.steps))
    trace = dict(steps=[[round(s[0], 5), *s[1:]] for s in rec.steps], lost=[[round(t, 5), n] for t, n in rec.lost], handed=handed,
                 submitted={k: round(t, 5) for k, t in rec.submitted.items()}, requests=[[round(r[0], 5), r[1], r[2]] for r in reqs],
                 finished=sorted(rec.finished), end=rec.end, times={k: [round(t, 4) for t in ts] for k, ts in rec.times.items()})
    return row, trace


def cut_off(path):
    """Did a crash leave half a line at the end? The next row must not be glued to it."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 1))
        return size > 0 and f.read() != b"\n"


def main(job, extra=None):
    os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"   # scheduler in this process, so that it can be read
    t = time.time()
    import torch, transformers, vllm
    from vllm import LLM
    kw = dict(
        model=job["model"], dtype="float16", max_model_len=MAX_LEN, block_size=BLOCK, num_gpu_blocks_override=BLOCKS,
        max_num_batched_tokens=MAX_BATCH, enable_prefix_caching=False, disable_log_stats=False,
        async_scheduling=False, gpu_memory_utilization=0.85, enable_extensible_kv_cache=False,
        enforce_eager=bool(job.get("eager")), seed=0, max_num_seqs=MAX_SEQS, **SETTINGS[job["setting"]])
    if not job.get("eager"):
        kw["compilation_config"] = {"cudagraph_capture_sizes": CAPTURE}
    kw.update(extra or {})
    llm = LLM(**kw)
    sched = llm.llm_engine.engine_core.engine_core.scheduler
    got = dict(watermark=sched.scheduler_config.watermark, watermark_blocks=sched.kv_cache_manager.watermark_blocks,
               reserve_full_lifecycle=sched.scheduler_reserve_full_lifecycle, blocks=sched.kv_cache_manager.block_pool.num_gpu_blocks,
               block_size=sched.block_size, async_scheduling=bool(sched.scheduler_config.async_scheduling),
               prefix_caching=sched.kv_cache_manager.enable_caching, max_num_seqs=sched.scheduler_config.max_num_seqs,
               max_num_batched_tokens=sched.scheduler_config.max_num_batched_tokens, scheduler=type(sched).__name__)
    s = SETTINGS[job["setting"]]
    want = dict(watermark=s.get("watermark", 0.0), watermark_blocks=int(s.get("watermark", 0.0) * BLOCKS),
                reserve_full_lifecycle=s.get("scheduler_reserve_full_lifecycle", False), blocks=BLOCKS, block_size=BLOCK,
                async_scheduling=False, prefix_caching=False, max_num_seqs=MAX_SEQS, max_num_batched_tokens=MAX_BATCH)
    bad = {k: (got[k], v) for k, v in want.items() if got[k] != v}
    if bad:
        raise SystemExit(f"SETTINGS WRONG inside the running scheduler (got, wanted): {bad}")
    code = {f: hashlib.sha256(open(sys.modules[f].__file__, "rb").read()).hexdigest()
            for f in ("vllm.config.scheduler", "vllm.engine.arg_utils", "vllm.v1.core.kv_cache_manager", "vllm.v1.core.sched.scheduler")}
    env = dict(vllm=vllm.__version__, torch=torch.__version__, cuda=torch.version.cuda, transformers=transformers.__version__,
               gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no GPU", engine_start_s=round(time.time() - t, 1),
               running_settings=got, code_sha256=code)
    print("PROGRESS engine ready", job["setting"], f"{env['engine_start_s']} s", flush=True)
    eos = llm.get_tokenizer().eos_token_id
    meter = Meter(sched)
    for _ in range(2):      # not measured; the second one is a speed check: the same work in every engine
        one_run(llm, sched, meter, eos, [(0.0, 256, 64)] * 16, "probe", 0, 0, 60)
        env["probe_s"] = round(meter.rec.end, 3)
    conv = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_windows.json")))
    os.makedirs(job["traces"], exist_ok=True)
    for c in job["cells"]:
        work, load, seed = c["work"], c["load"], c["seed"]
        if "requests" in c:                                             # the length check: [prompt, answer, max_tokens], all at once
            reqs, caps, warm, window, grace = [(0.0, p, o) for p, o, _ in c["requests"]], [x[2] for x in c["requests"]], 0, 0, 120
        else:
            warm, window, grace = c.get("times") or (steady.WARM[work], steady.WINDOW, steady.GRACE)   # only the rehearsal has its own times
            reqs, caps = steady.arrivals(work, load, seed, conv, horizon=warm + window + grace), None
        r, trace = one_run(llm, sched, meter, eos, reqs, f"tokens-{seed}", warm, window, grace, caps)
        row = dict(phase=job["phase"], setting=job["setting"], work=work, load=load, seed=seed, rep=job.get("rep"), order=job.get("order"),
                   place=c.get("place"), machine=job.get("machine"), eager=bool(job.get("eager")), at=time.strftime("%Y-%m-%dT%H:%M:%S"), **r, env=env)
        with gzip.open(os.path.join(job["traces"], f"{job['phase']}-{work}-{load}-{job['setting']}-s{seed}.json.gz"), "wt") as f:
            json.dump(trace, f)
        with open(job["out"], "a") as f:
            f.write("\n" * cut_off(job["out"]) + json.dumps(row) + "\n")
            f.flush()
            os.fsync(f.fileno())
        print(f"PROGRESS {job['setting']} {work} {load} seed {seed}: {r['end']:.0f} s, {r['tok_per_s']:.0f} tok/s, first token {r['ttft_mean'] or 0:.1f} s, "
              f"{r['preemptions']} stops, checks {'ok' if r['lengths_ok'] and r['ledger_ok'] else 'WRONG'}", flush=True)


if __name__ == "__main__":
    main(json.load(open(sys.argv[1])))
