"""Bursts of 128 requests with vLLM's asynchronous scheduling off and on, prefix caching off and on. No model.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/async/replay_stairs.py work/src conv.csv OUT.json [check]
conv.csv: https://github.com/Azure/AzurePublicDataset, data/AzureLLMInferenceTrace_conv.csv. "check" replays only the runs that were timed on the T4."""
import collections, csv, json, os, sys, tempfile
from multiprocessing import Pool
sys.path.insert(0, os.getcwd()); os.environ.setdefault("AS", json.dumps(sys.argv[1:])); SRC, CSV, OUT, *CHECK = json.loads(os.environ["AS"]); sys.argv = ["x", SRC, "/tmp"]
import round3_expect as E  # noqa: E402
A = E.A; FIT = json.load(open("gpu/prefix-caching/stairs_fit.json"))       # recorded T4 steps, gpu/prefix-caching/STAIRS.md
R = [(int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(CSV))]; R = [x for x in R if x[1] > 0 and x[0] <= 3000]; SETS = 36


def step_s(w, n, m):
    F, G = FIT[w]
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


def replay(w, q, rule, caching, depth):
    """depth 1: synchronous. depth 2: two steps in flight, as EngineCore.step_with_batch_queue does it (vLLM's default)."""
    with tempfile.TemporaryDirectory() as d:
        json.dump(A.OPT, open(os.path.join(d, "config.json"), "w"))
        s = A.create_scheduler(model=d, skip_tokenizer_init=True, max_num_seqs=256, max_num_batched_tokens=8192, max_model_len=4096, num_blocks=2048, block_size=16,
                               enable_prefix_caching=caching, async_scheduling=depth > 1, scheduler_reserve_full_lifecycle=rule == "full")
    if rule.startswith("wm"): s.kv_cache_manager.watermark_blocks = int(float(rule[2:]) * 2048)
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(16, A.sha256); live = {}
    for i, (p, o) in enumerate(q):
        r = A.Request(str(i), [1000 + i] * p, A.SamplingParams(max_tokens=o, min_tokens=o, ignore_eos=True), None, block_hasher=hasher); live[r.request_id] = r; s.add_request(r)
    flight = collections.deque(); steps = tokens = sec = 0
    while s.has_requests() or flight:
        if s.should_schedule():
            o = s.schedule(); n = o.total_num_scheduled_tokens; steps += n > 0; tokens += n; v = list(o.num_scheduled_tokens.values()); one = sum(x == 1 for x in v); sec += step_s(w, one, n - one) if n else 0; flight.append(o)
            if len(flight) < depth and (n or s.should_schedule()): continue
        o = flight.popleft(); ids = list(o.num_scheduled_tokens)
        s.update_from_output(o, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=[[] if live[i].is_prefill_chunk and depth == 1 else [7] for i in ids], logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
    assert all(r.is_finished() and r.num_output_tokens == q[int(i)][1] for i, r in live.items())
    return sec, steps, tokens, sum(r.num_preemptions for r in live.values())


def job(a):
    w, d, rule, caching, depth = a
    q = E.requests(w, d, 128) if CHECK or w == "long" else R[d * 487:d * 487 + 128]
    sec, st, tk, pr = replay(w, q, rule, caching, depth); out = sum(o for _, o in q)
    return dict(work=w, seed=d, setting=rule, caching=caching, depth=depth, steps=st, scheduled=tk, stops=pr, repeated=tk - sum(p + o - 1 for p, o in q), out=out, seconds=sec)


if __name__ == "__main__":
    RULES = ("default", "wm0.02", "wm0.05", "full"); D = range(3 if CHECK else SETS)
    with Pool(6) as p: rows = p.map(job, [(w, d, r, c, k) for w in ("chat", "long") for d in D for c in ((False,) if CHECK else (False, True)) for k in (1, 2) for r in RULES], chunksize=2)
    json.dump(rows, open(OUT, "w"))
    if CHECK:
        for r in rows: print({k: r[k] for k in ("work", "seed", "setting", "depth", "steps", "stops", "repeated")})
