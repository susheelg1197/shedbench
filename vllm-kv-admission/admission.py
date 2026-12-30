"""Drive vLLM's real Scheduler and KVCacheManager on CPU, with no model.

Usage (from run.sh): python admission.py {gate|grid|fixed} VLLM_SRC [OUT.json]
Every request gets one fake token per step it is scheduled, and EOS at a
pre-drawn length. Time is counted in scheduler steps, not seconds.
"""
import json
import math
import os
import random
import sys
import tempfile
from multiprocessing import Pool

SRC = sys.argv[2]
sys.path.insert(0, SRC)
os.environ["PYTHONPATH"] = SRC  # vLLM inspects the model class in a subprocess
os.environ["VLLM_TARGET_DEVICE"] = "cpu"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ.setdefault("VLLM_LOGGING_LEVEL", "ERROR")

from tests.v1.core.utils import EOS_TOKEN_ID, create_scheduler  # noqa: E402
import vllm.triton_utils  # noqa: E402
from vllm.sampling_params import SamplingParams  # noqa: E402
from vllm.utils.hashing import sha256  # noqa: E402
from vllm.v1.core.kv_cache_utils import (  # noqa: E402
    get_request_block_hasher,
    init_none_hash,
)
from vllm.v1.core.sched.scheduler import Scheduler  # noqa: E402
from vllm.v1.outputs import ModelRunnerOutput  # noqa: E402
from vllm.v1.request import Request  # noqa: E402

SEQS, BATCH = 256, 8192
BLOCK = 16
FRACTION = 0.25
RULES = ["default", "wm0.02", "wm0.05", "full", "frac0.25"]
SLACKS = ["1x", "4x", "16x", "4x-own", "16x-own"]
MEAN_OUT = {"short": 128, "heavy": 512}
MEAN_PROMPT = 512
N, SEEDS, BLOCKS, MAX_LEN = 512, 5, 2048, 16384

# A local copy of the opt-125m config, so that nothing is downloaded.
OPT = dict(
    model_type="opt", architectures=["OPTForCausalLM"], hidden_size=768,
    num_attention_heads=12, num_hidden_layers=12, ffn_dim=3072, vocab_size=50272,
    word_embed_proj_dim=768, max_position_embeddings=MAX_LEN, bos_token_id=2,
    eos_token_id=2, pad_token_id=1, torch_dtype="float16",
)


class FractionScheduler(Scheduler):
    """PR #66680's gate, reserving only a fixed fraction of max_tokens."""

    def _lifecycle_main_tokens(self, request):
        want = request.num_prompt_tokens + math.ceil(FRACTION * request.max_tokens)
        return min(max(want, request.num_tokens), self.max_model_len)


def build(rule, blocks, max_len, prefix_caching):
    vllm.triton_utils.HAS_TRITON = True  # vLLM asks for it on x86 CPUs to run models; none is run here
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "config.json"), "w") as f:
            json.dump(OPT, f)
        s = create_scheduler(
            model=d, skip_tokenizer_init=True, max_num_seqs=SEQS,
            max_num_batched_tokens=BATCH, max_model_len=max_len, num_blocks=blocks,
            block_size=BLOCK, enable_prefix_caching=prefix_caching,
            scheduler_reserve_full_lifecycle=rule.startswith(("full", "frac")),
            scheduler_cls=FractionScheduler if rule.startswith("frac") else Scheduler,
        )
    if rule.startswith("wm"):  # create_scheduler pins watermark to 0
        s.kv_cache_manager.watermark_blocks = int(float(rule[2:]) * blocks)
    return s


def simulate(rule, reqs, blocks=BLOCKS, max_len=MAX_LEN, prefix_caching=False):
    """reqs: list of (arrival step, prompt tokens, output tokens, max_tokens)."""
    s = build(rule, blocks, max_len, prefix_caching)
    pool = s.kv_cache_manager.block_pool
    usable = pool.get_num_free_blocks()
    init_none_hash(sha256)
    hasher = get_request_block_hasher(BLOCK, sha256)
    lost = [0]  # tokens computed for a request before it was preempted
    preempt = s._preempt_request

    def counted(request, *a, **k):
        lost[0] += request.num_computed_tokens
        return preempt(request, *a, **k)

    s._preempt_request = counted
    live, first, done = {}, {}, {}
    i = step = busy = scheduled = wait_steps = max_running = 0
    free_waiting = 0.0
    while len(done) < len(reqs):
        while i < len(reqs) and reqs[i][0] <= step:
            _, p, _, cap = reqs[i]
            sp = SamplingParams(max_tokens=cap)
            sp.update_from_generation_config({}, EOS_TOKEN_ID)
            r = Request(str(i), [1000 + i] * p, sp, None, block_hasher=hasher)
            live[r.request_id] = r
            s.add_request(r)
            i += 1
        if not live:
            step = max(step + 1, math.ceil(reqs[i][0]))
            continue
        out = s.schedule()
        assert out.total_num_scheduled_tokens > 0, "scheduler stalled"
        scheduled += out.total_num_scheduled_tokens
        busy += 1
        step += 1
        max_running = max(max_running, len(s.running))
        if len(s.waiting):
            wait_steps += 1
            free_waiting += pool.get_num_free_blocks() / usable
        ids, toks = list(out.num_scheduled_tokens), []
        for rid in ids:
            r = live[rid]
            if r.is_prefill_chunk:
                toks.append([])
                continue
            last = r.num_output_tokens + 1 == reqs[int(rid)][2]
            toks.append([EOS_TOKEN_ID if last else 7])
            first.setdefault(rid, step)
        s.update_from_output(out, ModelRunnerOutput(
            req_ids=ids, sampled_token_ids=toks, logprobs=None,
            prompt_logprobs_dict={}, pooler_output=[]))
        for rid in ids:
            if live[rid].is_finished():
                done[rid] = live.pop(rid)
    # Ledgers
    for rid, r in done.items():
        assert r.num_output_tokens == reqs[int(rid)][2]
    assert pool.get_num_free_blocks() == usable, "blocks leaked"
    needed = sum(p + o - 1 for _, p, o, _ in reqs)
    recomputed = scheduled - needed
    if not prefix_caching:
        assert recomputed == lost[0], (recomputed, lost[0])
    waits = sorted(first[str(k)] - r[0] for k, r in enumerate(reqs))
    return dict(
        preemptions=sum(r.num_preemptions for r in done.values()),
        recomputed_pct=100 * recomputed / needed,
        free_pct=100 * free_waiting / wait_steps if wait_steps else None,
        tok_per_step=sum(r[2] for r in reqs) / (step - reqs[0][0]),
        wait_mean=sum(waits) / len(waits), wait_p99=waits[int(0.99 * len(waits))],
        steps=busy, scheduled=scheduled, max_running=max_running,
        mean_batch=scheduled / busy,
    )


def workload(kind, arrival, slack, seed):
    rng = random.Random(f"{kind}-{arrival}-{seed}")
    mean = MEAN_OUT[kind]
    prompts = [rng.randint(410, 614) for _ in range(N)]
    if kind == "short":
        outs = [rng.randint(64, 192) for _ in range(N)]
        footprint = MEAN_PROMPT + mean / 2
        true_mean = mean
    else:
        def draw(r):
            return min(max(round(r.lognormvariate(math.log(mean) - 0.5, 1)), 1), 4 * mean)
        outs = [draw(rng) for _ in range(N)]
        big = [draw(random.Random(k)) for k in range(100000)]
        true_mean = sum(big) / len(big)
        footprint = MEAN_PROMPT + sum(x * x for x in big) / (2 * sum(big))
    if arrival == "burst":
        times = [0] * N
    else:
        rate = 0.9 * (BLOCKS * BLOCK / footprint) / true_mean
        t, times = 0.0, []
        for _ in range(N):
            t += rng.expovariate(rate)
            times.append(t)
    k = int(slack.split("x")[0])
    own = slack == "1x" or slack.endswith("own")
    return [(t, p, o, k * o if own else k * mean) for t, p, o in zip(times, prompts, outs)]


def job(a):
    pc, kind, arrival, slack, rule, seed = a
    r = simulate(rule, workload(kind, arrival, slack, seed), prefix_caching=pc)
    return dict(pc=pc, kind=kind, arrival=arrival, slack=slack, rule=rule, seed=seed, **r)


def gate():
    """ukisaru's A10G runs: 156 requests at once, 2048 + 64 tokens.

    The published counts cover one run of 4 generations (a warm-up and 3 timed,
    see run_case.py in ukisaru/tms), so one generation here is multiplied by 4.
    """
    ok = True
    for tokens, rule, want in [
        (25392, "default", 0), (25280, "default", 60), (27408, "default", 56),
        (27456, "default", 4), (30976, "default", 44), (30976, "full", 0),
    ]:
        r = simulate(rule, [(0, 2048, 64, 64)] * 156, blocks=tokens // BLOCK, max_len=2176)
        got = 4 * r["preemptions"]
        good = (got > 0) == (want > 0) and (want <= 20 or abs(got / want - 1) <= 0.25)
        ok &= good
        print(f"{tokens} {rule:8} published {want:3} here {got:3} "
              f"max running {r['max_running']} steps {r['steps']} {'ok' if good else 'MISS'}")
    print("GATE", "PASSED" if ok else "FAILED")


def fixed():
    """Post-hoc: issue #64460's shape, 120 equal requests at once, 400 + 1000."""
    print("| Rule | Cap | Preemptions | Recomputed % | Tokens per step | Mean wait, steps |")
    print("|---|---|---|---|---|---|")
    for cap in (1000, 4000, 16000):
        for rule in RULES:
            if cap > 1000 and rule in RULES[:3]:
                continue
            r = simulate(rule, [(0, 400, 1000, cap)] * 120, blocks=2000)
            print(f"| {rule} | {cap // 1000}x | {r['preemptions']} | {r['recomputed_pct']:.1f} "
                  f"| {r['tok_per_step']:.2f} | {r['wait_mean']:.0f} |")


if __name__ == "__main__":
    if sys.argv[1] == "gate":
        gate()
    elif sys.argv[1] == "fixed":
        fixed()
    else:
        jobs = [(pc, k, a, s, r, seed) for pc in (False, True) for k in MEAN_OUT
                for a in ("burst", "steady") for s in SLACKS for r in RULES
                for seed in range(SEEDS)]
        with Pool() as p:
            rows = p.map(job, jobs, chunksize=1)
        with open(sys.argv[3], "w") as f:
            json.dump(rows, f)
        print(len(rows), "runs written to", sys.argv[3])
