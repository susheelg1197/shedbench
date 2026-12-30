"""Timed bursts on vLLM's CPU backend, prefix caching off and on, default and 5% watermark.
usage: python run_cpu.py CASE OUT.jsonl [first]     CASE: long-0 .. chat-2, steady-chat-0 .. steady-long-2, or trial. `first` rotates the order of the four settings.
Every setting gets its own process and engine; all four run one after another on the same machine."""
import gc, hashlib, json, os, platform, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = [("default", False), ("wm0.05", True), ("wm0.05", False), ("default", True)]
if os.environ.get("TEST") == "default":     # DEFAULT-PLAN.md: caching on, the default twice to show the noise
    SETTINGS = [("default", True), ("wm0.02", True), ("default-again", True), ("wm0.05", True)]
if os.environ.get("TEST") == "limits":      # LIMITS-PLAN.md: a request limit against the watermark, caching on
    SETTINGS = [("default", True), ("wm0.05", True), ("seqs26", True), ("seqs32", True)]
if os.environ.get("TEST") == "limits2":     # LIMITS-PLAN-2.md
    SETTINGS = [("default", True), ("wm0.05", True), ("seqs24", True), ("seqs32", True)]
if os.environ.get("TEST") == "limits-equal":
    SETTINGS = [("default", True), ("wm0.05", True), ("seqs25", True), ("seqs23", True)]
if os.environ.get("TEST") == "both":        # LIMIT-AND-WATERMARK.md: a limit about 8 too high, alone and with the watermark
    q = "seqs40" if sys.argv[1:] and "long" in " ".join(sys.argv[1:3]) else "seqs32"
    SETTINGS = [("default", True), (q, True), (f"{q}+wm0.05", True), ("wm0.05", True)]
if os.environ.get("TEST") == "block":       # BLOCK-PLAN.md: 2% with blocks of 32 and of 128 (the CPU build's default), caching on
    SETTINGS = [("default+bs32", True), ("wm0.02+bs128", True), ("wm0.02+bs32", True), ("default+bs128", True)]
SHIPPED = os.environ.get("TEST") == "shipped"   # SHIPPED-PLAN.md: what `vllm serve` uses on a CPU when nothing is set: blocks of 128, 2,048 tokens per step, 128 running requests, caching on
if SHIPPED:
    SETTINGS = [("default+bs128", True), ("wm0.02+bs128", True), ("default-again+bs128", True), ("wm0.05+bs128", True)]
DECODE = os.environ.get("DECODE") == "1"      # ../decode-only: every prompt arrives ready-made through vLLM's DecodeBenchConnector, once
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
PATCH = [
    ("    gc.collect()\n    assert meter.pool", "    gc.collect()\n    assert (not CACHING) or llm.reset_prefix_cache(), 'the prefix cache was not emptied'\n    assert meter.pool"),
    ("ledger_ok=meter.scheduled == needed + lost,", "ledger_ok=(needed <= meter.scheduled <= needed + lost) if CACHING else meter.scheduled == needed + lost,"),
]


if DECODE:      # a delivered prompt costs one token instead of its whole length
    PATCH.append(("sum(reqs[k][1] + reqs[k][2] - 1 for k in lens)", "sum(reqs[k][2] for k in lens)"))


def trial():
    """A small made-up burst. It overflows the cache on purpose, and says nothing about the real cases."""
    return dict(requests=[(300, 200 + 10 * k) for k in range(24)], expected={}, blocks=256)


def steady_case(case, steady):
    """The T4's overload (1.4 times capacity, or LOAD; same requests, same arrival pattern), with every time multiplied by stretch.json's factor."""
    _, work, seed = case.split("-")
    k = json.load(open(os.path.join(HERE, "stretch.json")))[work]
    warm, window, grace = steady.WARM[work], steady.WINDOW, steady.GRACE
    conv = json.load(open(os.path.join(HERE, os.environ.get("CHAT_SETS", "chat_windows.json"))))
    reqs = steady.arrivals(work, float(os.environ["LOAD"]) if "LOAD" in os.environ else "above", int(seed), conv, horizon=warm + window + grace)
    return [(t * k, p, o) for t, p, o in reqs], warm * k, window * k, grace * k


def one(case, setting, caching, out, order):
    os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
    text = open(os.path.join(HERE, "bench.py")).read()
    for a, b in PATCH:
        assert text.count(a) == 1
        text = text.replace(a, b)
    sys.path.insert(0, HERE)
    B = {"__name__": "bench", "__file__": os.path.join(HERE, "bench.py"), "CACHING": caching}
    exec(compile(text, "bench.py", "exec"), B)
    timed = case.startswith("steady-")
    mark = next((float(x[2:]) for x in setting.split("+") if x.startswith("wm")), 0.0)
    size = next((int(x[2:]) for x in setting.split("+") if x.startswith("bs")), 32)
    seqs = next((int(x[4:]) for x in setting.split("+") if x.startswith("seqs")), 128 if SHIPPED else 256)
    batch = 2048 if SHIPPED else 8192
    cases = os.environ.get("CASES") or ("cases_both.json" if os.environ.get("TEST") == "both" else "cases_limits2.json" if os.environ.get("TEST") == "limits2" else "cases_limits.json" if os.environ.get("TEST", "").startswith("limits") else "cases_default.json" if os.environ.get("TEST") == "default" else "cases.json")
    both = os.environ.get("ASYNC") == "1"       # vLLM's own default; every test before gpu/async/timed had it off
    c = trial() if case == "trial" else dict(expected={}) if timed else json.load(open(os.path.join(HERE, cases)))[case]
    if DECODE and case != "trial":
        c["expected"] = {k: v[:3] for k, v in json.load(open(os.path.join(HERE, "../decode-only/expected.json")))[case].items()}
    blocks = c.get("blocks", 1024) * 32 // size
    import torch, vllm
    from vllm import LLM
    t = time.time()
    llm = LLM(model=MODEL, dtype=os.environ.get("DTYPE", "bfloat16"), max_model_len=4096, block_size=size, num_gpu_blocks_override=blocks,
              max_num_batched_tokens=batch, max_num_seqs=seqs, enable_prefix_caching=caching, disable_log_stats=False,
              async_scheduling=both, seed=0, **({"watermark": mark} if mark else {}),
              **({"kv_transfer_config": {"kv_connector": "DecodeBenchConnector", "kv_role": "kv_both"}} if DECODE else {}))
    sched = llm.llm_engine.engine_core.engine_core.scheduler
    got = dict(watermark=sched.scheduler_config.watermark, blocks=sched.kv_cache_manager.block_pool.num_gpu_blocks, block_size=sched.block_size,
               caching=sched.kv_cache_manager.enable_caching, seqs=sched.scheduler_config.max_num_seqs, batch=sched.scheduler_config.max_num_batched_tokens,
               asynchronous=bool(sched.scheduler_config.async_scheduling), connector=type(sched.connector).__name__)
    want = dict(watermark=mark, blocks=blocks, block_size=size, caching=caching, seqs=seqs, batch=batch, asynchronous=both, connector="DecodeBenchConnector" if DECODE else "NoneType")
    assert got == want, (got, want)
    start = time.time() - t
    eos, meter = llm.get_tokenizer().eos_token_id, B["Meter"](sched)
    B["one_run"](llm, sched, meter, eos, [(0.0, 256, 32)] * 8, "probe", 0, 0, 1e9)      # warm-up, not measured
    if timed:
        reqs, warm, window, grace = steady_case(case, B["steady"])
    else:
        reqs, warm, window, grace = [(0.0, p, o) for p, o in c["requests"]], 0, 0, 1e9
    r, trace = B["one_run"](llm, sched, meter, eos, reqs, f"tokens-{case}", warm, window, grace)
    exp = c["expected"].get(f"{setting.removesuffix('-again')}|{'on' if caching else 'off'}{'|decode' if DECODE else ''}")
    row = dict(case=case, load=os.environ.get("LOAD"), setting=setting, caching=caching, asynchronous=both, decode=DECODE, order=order, seconds=r["end"], tokens=sum(o for _, _, o in reqs), stops=len(meter.rec.lost),
               steps=len(meter.rec.steps), scheduled=meter.scheduled, expected=exp, replay_ok=None if exp is None else [len(meter.rec.lost), len(meter.rec.steps), meter.scheduled] == exp,
               lengths_ok=r["lengths_ok"], ledger_ok=r["ledger_ok"], completed=r["completed"], ttft_mean=r["ttft_mean"], engine_start_s=round(start, 1),
               vllm=vllm.__version__, torch=torch.__version__, machine=machine(), job=os.environ.get("GITHUB_RUN_ID"), rep=os.environ.get("REP"), at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               window={k: v for k, v in r.items() if isinstance(v, (int, float, type(None)))} if timed else None,
               # start, one-token parts, other tokens of every step: enough to fit the cost of a step again
               step_log=[[round(s[0], 4), s[1], s[2]] for s in meter.rec.steps] + [[round(r["end"], 4), 0, 0]])
    with open(out, "a") as f:
        f.write(json.dumps(row) + "\n")
    print("ROW", {k: v for k, v in row.items() if k != "step_log"}, flush=True)


def machine():
    try:
        cpu = subprocess.run(["lscpu"], capture_output=True, text=True).stdout
        name = [x.split(":", 1)[1].strip() for x in cpu.splitlines() if x.startswith("Model name")]
        flags = [f for f in ("avx2", "avx512f", "avx512_bf16", "amx_bf16", "bf16", "sve2") if f in cpu.split()]
        return dict(name=", ".join(name), flags=flags, cpus=os.cpu_count(), arch=platform.machine())
    except OSError:
        return platform.platform()


if __name__ == "__main__":
    if sys.argv[1] == "one":
        one(sys.argv[2], sys.argv[3], sys.argv[4] == "on", sys.argv[5], int(sys.argv[6]))
    else:
        case, out, first = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0
        order = SETTINGS[first:] + SETTINGS[:first]
        bad = 0
        for k, (s, c) in enumerate(order):
            bad += subprocess.run([sys.executable, __file__, "one", case, s, "on" if c else "off", out, str(k)]).returncode != 0
        sys.exit(1 if bad else 0)
