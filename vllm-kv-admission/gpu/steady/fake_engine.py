"""A stand-in for vLLM for the self-test: first come first served, 16-token blocks, stops the newest request, virtual clock.

It has only the parts of vLLM's interface that bench.py touches. It is NOT a model of vLLM; numbers from it mean nothing.
As a script (python fake_engine.py job.json) it runs bench.main with this engine, which the notebook test uses.
"""
import hashlib, os, sys, types


class Clock:
    def __init__(self): self.t = 100.0
    def perf_counter(self): self.t += 1e-6; return self.t
    def sleep(self, s): self.t += max(s, 1e-6)
    def time(self): return self.t
    def strftime(self, f): return "2026-01-01T00:00:00"


class Pool:
    def __init__(self, n): self.num_gpu_blocks, self.free = n, n - 1
    def get_num_free_blocks(self): return self.free


class Req:
    def __init__(self, rid, prompt, p): self.rid, self.prompt, self.p, self.out, self.num_computed_tokens, self.blocks = rid, prompt, p, 0, 0, 0
    @property
    def total(self): return self.prompt + self.out


class Sched:
    def __init__(self, kw):
        self.pool = Pool(kw["num_gpu_blocks_override"]); self.block_size, self.budget = kw["block_size"], kw["max_num_batched_tokens"]
        self.scheduler_reserve_full_lifecycle = kw.get("scheduler_reserve_full_lifecycle", False)
        w = kw.get("watermark", 0.0); self.max_len = kw["max_model_len"]
        self.kv_cache_manager = types.SimpleNamespace(block_pool=self.pool, watermark_blocks=int(w * self.pool.num_gpu_blocks), enable_caching=False)
        self.scheduler_config = types.SimpleNamespace(watermark=w, async_scheduling=False, max_num_seqs=kw["max_num_seqs"], max_num_batched_tokens=self.budget)
        self.waiting, self.running, self.requests, self.done_ids, self.stops = [], [], {}, [], 0
    need = lambda self, n: -(-n // self.block_size)
    def free(self, r): self.pool.free += r.blocks; r.blocks = 0
    def has_requests(self): return bool(self.requests or self.done_ids)

    def _preempt_request(self, r, *a):
        self.free(r); r.num_computed_tokens = 0; self.waiting.insert(0, r); self.stops += 1

    def schedule(self, *a):
        self.done_ids, left, n, i = [], self.budget, {}, 0; stops = self.stops
        while i < len(self.running):
            r = self.running[i]; x = min(r.total - r.num_computed_tokens, left)
            while self.need(r.num_computed_tokens + x) - r.blocks > self.pool.free and self.running[-1] is not r:
                self._preempt_request(self.running.pop())
            grow = self.need(r.num_computed_tokens + x) - r.blocks
            if grow > self.pool.free:                       # it is the newest itself
                assert i, "one request does not fit"
                self._preempt_request(self.running.pop()); break
            self.pool.free -= grow; r.blocks += grow
            if x: n[r.rid] = x; left -= x
            i += 1
        held = lambda: sum(self.need(r.prompt + r.p.max_tokens) for r in self.running)
        while self.waiting and left and self.stops == stops:
            r = self.waiting[0]; x = min(r.total, left); whole = self.need(r.total)
            if self.running and whole + self.kv_cache_manager.watermark_blocks > self.pool.free: break
            if self.scheduler_reserve_full_lifecycle and held() + self.need(min(r.prompt + r.p.max_tokens, self.max_len)) > self.pool.num_gpu_blocks - 1: break
            self.waiting.pop(0); self.running.append(r); r.blocks = self.need(x); self.pool.free -= r.blocks; n[r.rid] = x; left -= x
        return types.SimpleNamespace(num_scheduled_tokens=n, total_num_scheduled_tokens=sum(n.values()))

    def update_from_output(self, so, mo):
        out = []
        for rid, x in so.num_scheduled_tokens.items():
            r = self.requests[rid]; r.num_computed_tokens += x
            if r.num_computed_tokens == r.total:
                r.out += 1
                if r.out == r.p.min_tokens + 1: self.free(r); self.running.remove(r); del self.requests[rid]; self.done_ids.append(rid); out.append(r)
        return out


class Engine:
    def __init__(self, kw, clock):
        self.s, self.c, self.k = Sched(kw), clock, 0
        self.engine_core = types.SimpleNamespace(engine_core=types.SimpleNamespace(scheduler=self.s))
    def has_unfinished_requests(self): return bool(self.s.requests)
    def add_request(self, rid, prompt, p):
        self.k += 1; full = f"{rid}-{self.k:08x}"; r = Req(full, len(prompt["prompt_token_ids"]), p); self.s.requests[full] = r; self.s.waiting.append(r); return full
    def abort_request(self, ids, internal=False):
        assert internal
        for i in ids:
            r = self.s.requests.pop(i); self.s.free(r); self.s.done_ids.append(i)
            (self.s.running if r in self.s.running else self.s.waiting).remove(r)
    def step(self):
        so = self.s.schedule(); n = so.num_scheduled_tokens
        whole = {rid: self.s.requests[rid].num_computed_tokens + x == self.s.requests[rid].total for rid, x in n.items()}
        made = sum(whole.values()); self.c.t += 0.016 + 0.0011 * made + 0.0002 * (sum(n.values()) - made) if n else 1e-4
        done = self.s.update_from_output(so, types.SimpleNamespace(req_ids=list(n), sampled_token_ids=[[7] if whole[r] else [] for r in n]))
        return [types.SimpleNamespace(finished=True, request_id=r.rid.rsplit("-", 1)[0], outputs=[types.SimpleNamespace(token_ids=[7] * r.out, finish_reason="stop")]) for r in done]


class LLM:
    clock = Clock()
    def __init__(self, **kw): self.llm_engine = Engine(kw, LLM.clock)
    def get_metrics(self): return [types.SimpleNamespace(name="vllm:num_preemptions", value=self.llm_engine.s.stops)]
    def get_tokenizer(self): return types.SimpleNamespace(eos_token_id=2)


def install(version="0.36.0rc1.dev647+g2b62252d5"):
    """Fake torch, transformers and vllm modules, and a virtual clock inside bench."""
    def mod(name, **kw):
        m = types.ModuleType(name); m.__file__ = __file__; m.__dict__.update(kw); sys.modules[name] = m; return m
    SP = lambda **k: types.SimpleNamespace(**k)
    mod("torch", __version__="fake", version=types.SimpleNamespace(cuda="fake"), cuda=types.SimpleNamespace(is_available=lambda: True, get_device_name=lambda i: "Tesla T4"))
    mod("transformers", __version__="fake"); mod("vllm", __version__=version, LLM=LLM, SamplingParams=SP)
    mod("vllm.sampling_params", RequestOutputKind=types.SimpleNamespace(FINAL_ONLY=2))
    for f in ("vllm.config.scheduler", "vllm.engine.arg_utils", "vllm.v1.core.kv_cache_manager", "vllm.v1.core.sched.scheduler"): mod(f)
    sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1])) if len(sys.argv) > 1 and sys.argv[1].endswith("bench.py") else os.path.dirname(os.path.abspath(__file__)))
    import bench
    bench.time = LLM.clock
    return bench


if __name__ == "__main__":        # called like: python fake_engine.py bench.py job.json
    import json
    b = install(); job = json.load(open(sys.argv[2])); die = os.environ.get("FAKE_DIE")
    if die and not os.path.exists(die):
        real, count = b.one_run, [0]
        def cut(*a, **k):
            count[0] += 1
            if count[0] == 4: open(die, "w").close(); open(job["out"], "a").write('{"phase": "main", "cut": '); os._exit(9)
            return real(*a, **k)
        b.one_run = cut
    b.main(job)
