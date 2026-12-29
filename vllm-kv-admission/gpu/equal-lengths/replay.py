"""Replays the load of vllm-project/vllm#77219 (ukisaru) on vLLM's scheduler and counts what their runner counts, step by step.
156 requests at once, 2,048 prompt and 64 answer tokens, prefix caching off, vLLM's asynchronous scheduling (its default); the counters cover four such passes and one with 1 answer token.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/equal-lengths/replay.py work/src [RULE:BLOCKS[:THEIR_FILE] ...]
RULE: default, full, wm0.02 ...   THEIR_FILE: a .sched.json of https://github.com/ukisaru/tms/tree/main/reports/where-the-time-goes/admit-to-finish/results/raw"""
import collections, hashlib, json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
SRC, JOBS = sys.argv[1], sys.argv[2:]; sys.argv = ["x", "gate", SRC, "/tmp"]
import admission as A  # noqa: E402
QUEUE = 2       # steps in flight with asynchronous scheduling


def scheduler(rule, blocks, max_len, caching=False):
    with tempfile.TemporaryDirectory() as d:
        json.dump(A.OPT, open(os.path.join(d, "config.json"), "w"))
        s = A.create_scheduler(model=d, skip_tokenizer_init=True, max_num_seqs=256, max_num_batched_tokens=8192, max_model_len=max_len, num_blocks=blocks,
                               block_size=16, enable_prefix_caching=caching, async_scheduling=True, scheduler_reserve_full_lifecycle=rule == "full")
    if rule.startswith("wm"): s.kv_cache_manager.watermark_blocks = int(float(rule[2:]) * blocks)
    return s


def replay(rule, blocks, passes, prompt=2048, caching=False):
    """passes: list of (requests, answer tokens). Returns [running, scheduled tokens] of every step, and the stops, as their runner records them."""
    s = scheduler(rule, blocks, prompt + 128, caching); A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(16, A.sha256) if caching else None; stops = [0]; old = s._preempt_request

    def preempt(*a, **k): stops[0] += 1; return old(*a, **k)
    s._preempt_request = preempt
    free = s.kv_cache_manager.block_pool.get_num_free_blocks(); Q, who = [], []
    for g, (n, out) in enumerate(passes):
        live = {}
        for i in range(n):
            sp = A.SamplingParams(max_tokens=out, min_tokens=out, ignore_eos=True); r = A.Request(f"{g}-{i}", [1000 + i + 200 * g] * prompt, sp, None, block_hasher=hasher); live[r.request_id] = r; s.add_request(r)
        flight = collections.deque()
        while s.has_requests() or flight:       # EngineCore.step_with_batch_queue: fill two steps, then wait for the older one
            if s.should_schedule():
                o = s.schedule(); Q.append([len(s.running), o.total_num_scheduled_tokens]); who.append(sorted(o.num_scheduled_tokens.items())); flight.append(o)
                if len(flight) < QUEUE and (o.total_num_scheduled_tokens or s.should_schedule()): continue
            o = flight.popleft(); ids = list(o.num_scheduled_tokens)
            s.update_from_output(o, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=[[7]] * len(ids) if ids else [], logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        assert all(r.is_finished() and r.num_output_tokens == out for r in live.values()); assert s.kv_cache_manager.block_pool.get_num_free_blocks() == free
    return Q, stops[0], who


def counters(rule, blocks, n=156, prompt=2048, out=64):
    Q, stops, who = replay(rule, blocks, [(n, out)] * 4 + [(n, 1)], prompt); Q = [q for q in Q if q != [0, 0]]; H = collections.Counter(q[0] for q in Q)
    return dict(rule=rule, blocks=blocks, steps=len(Q), preemptions=stops, max_running=max(H), prefill_tokens=sum(t for r, t in Q if t > r), decode_only_steps=sum(t <= r for r, t in Q),
                histogram={str(k): v for k, v in sorted(H.items())}, schedule=hashlib.sha256(json.dumps(who).encode()).hexdigest()[:16]), Q


if __name__ == "__main__":
    for j in JOBS:
        rule, b, *f = j.split(":"); r, q = counters(rule, int(b))
        if f:
            x = json.load(open(f[0])); r["theirs"] = dict(steps=x["steps"], preemptions=x["preempt"], histogram_equal=x["running"] == r["histogram"], steps_that_differ=sum(a != b for a, b in zip(x["seq"], q)) + abs(len(q) - len(x["seq"])))
        print(json.dumps(r))
