"""bench.py, patched by gpu_async.py, around vLLM's real asynchronous scheduler; the model and the clock are made up. No GPU.
usage (in vllm-kv-admission): work/venv/bin/python gpu/async/steady/test_meter.py work/src conv.csv"""
import collections, importlib.util, json, os, random, sys, types
from pathlib import Path
SRC, CSV = sys.argv[1:3]; os.environ["AS"] = json.dumps([SRC, CSV, "-"]); H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent), str(H.parents[1] / "steady"), os.getcwd()]
import replay as P  # noqa: E402
import steady  # noqa: E402
A = P.A; g = {}; exec((H / "gpu_async.py").read_text(), g); text = (H.parents[1] / "steady/bench.py").read_text()
bench = types.ModuleType("bench"); bench.__file__ = str(H.parents[1] / "steady/bench.py"); exec(compile(g["patched"](text), "bench", "exec"), bench.__dict__)


class Clock:
    t = 100.0
    def perf_counter(self): self.t += 1e-6; return self.t
    def sleep(self, s): self.t += max(s, 1e-6)
clock = bench.time = Clock()
bench.sampling = lambda out, cap, eos: A.SamplingParams(max_tokens=cap, min_tokens=out, ignore_eos=True)


class LLM:      # EngineCore.step_with_batch_queue with two steps in flight, as in gpu/async/replay.py
    def __init__(self, wm):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            json.dump(A.OPT, open(os.path.join(d, "config.json"), "w"))
            self.s = A.create_scheduler(model=d, skip_tokenizer_init=True, max_num_seqs=256, max_num_batched_tokens=8192, max_model_len=4096, num_blocks=2048, block_size=16, enable_prefix_caching=True, async_scheduling=True)
        self.s.kv_cache_manager.watermark_blocks = int(wm * 2048); A.init_none_hash(A.sha256); self.h = A.get_request_block_hasher(16, A.sha256)
        self.batch_queue = collections.deque(); self.k = 0; self.llm_engine = self; self.live = {}; self.stops = 0; self.engine_core = types.SimpleNamespace(engine_core=self)
        real = self.s._preempt_request
        def count(*a, **k): self.stops += 1; return real(*a, **k)
        self.s._preempt_request = count
    def add_request(self, rid, prompt, p):
        self.k += 1; r = A.Request(f"{rid}-{self.k}", prompt["prompt_token_ids"], p, None, block_hasher=self.h); self.live[r.request_id] = r; self.s.add_request(r); return r.request_id
    def has_unfinished_requests(self): return self.s.has_requests()
    def reset_prefix_cache(self): return self.s.reset_prefix_cache()
    def get_metrics(self): return [types.SimpleNamespace(name="vllm:num_preemptions", value=self.stops)]
    def abort_request(self, ids, internal): self.s.finish_requests(ids, A_ABORT); [self.live.pop(i) for i in ids]
    def step(self):
        q = self.batch_queue; clock.t += 1e-4
        if self.s.should_schedule() and self.s.has_requests():
            o = self.s.schedule(); n = o.total_num_scheduled_tokens; q.append(o)
            if len(q) < 2 and n: return []
        if not q: return []
        o = q.popleft(); ids = list(o.num_scheduled_tokens); t = o.total_num_scheduled_tokens; clock.t += 0.0154 + 0.0012 * len(ids) + 0.0003 * (t - len(ids)) if t else 0
        self.s.update_from_output(o, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=[[7] for i in ids], logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        done = [self.live.pop(i) for i in ids if i in self.live and self.live[i].is_finished()]
        return [types.SimpleNamespace(finished=True, request_id=r.request_id.rsplit("-", 1)[0], outputs=[types.SimpleNamespace(token_ids=list(r.output_token_ids), finish_reason="length")]) for r in done]


from vllm.v1.request import RequestStatus  # noqa: E402
A_ABORT = RequestStatus.FINISHED_ABORTED
conv = json.load(open(H.parents[1] / "steady/chat_windows.json")); bad = 0
for wm in (0, 0.02):
    llm = LLM(wm); m = bench.Meter(llm.s)
    for work in ("chat", "long"):
        for seed in range(2):
            w, win, gr = steady.WARM[work], steady.WINDOW, steady.GRACE
            reqs = steady.arrivals(work, "above", seed, conv, horizon=w + win + gr); r, _ = bench.one_run(llm, llm.s, m, 0, reqs, f"tokens-{seed}", w, win, gr)
            ok = r["lengths_ok"] and r["ledger_ok"] and r["preemptions_run"] == r["preemptions_vllm_metric"]; bad += not ok
            print(wm, work, seed, "ok" if ok else "WRONG", {k: r[k] for k in ("completed", "cancelled", "wrong_lengths", "preemptions_run", "ledger_gap", "steps_run")}, round(r["tok_per_s"]))
sys.exit(bad > 0)
