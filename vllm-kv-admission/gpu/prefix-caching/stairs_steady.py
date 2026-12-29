"""steady_caching.py with a clock read off recorded T4 steps (STAIRS=stairs_fit.json, FITKEY=chat, steady or long).
Copy of ../steady/cpu_clock.py with prefix caching as a switch (CACHING=0 or 1; STEADY=that folder).
Prediction only: vLLM's real scheduler on the CPU with steady arrivals and a MODELLED clock (no GPU, no model).

usage: python cpu_clock.py VLLM_SRC ADMISSION_DIR OUT.json [job ...]    a job is work:load:setting:seed[:capacity[:warm[:window[:grace]]]]
A step takes a + b x output tokens + c x other tokens. (a, b, c) were fitted on the burst runs of each workload.
"""
import json, os, sys, time
from multiprocessing import Pool
CACHING = os.environ["CACHING"] == "1"; HERE = os.environ["STEADY"]; SRC, ADM = sys.argv[1:3]
sys.path[:0] = [HERE, ADM]
import steady as S  # noqa: E402
FIT = {"long": (15.78e-3, 1.021e-3, 0.156e-3), "chat": (15.38e-3, 1.205e-3, 0.287e-3), "both": (17.76e-3, 0.583e-3, 0.415e-3)}


STAIRS = json.load(open(os.environ["STAIRS"]))[os.environ["FITKEY"]]     # recorded T4 steps, see STAIRS.md


def step_s(n, m):
    F, G = STAIRS
    if not m: return F[n]
    for (x0, y0), (x1, y1) in zip(G, G[1:]):
        if m <= x1: break
    return F[n] + y0 + (y1 - y0) * (m - x0) / (x1 - x0)


def load_conv():
    return json.load(open(os.environ.get("CHAT") or os.path.join(HERE, "chat_windows.json")))


def run(spec):
    argv, sys.argv = sys.argv, [sys.argv[0], "steady", SRC, "-"]   # admission.py reads the vLLM path from argv
    import admission as A
    sys.argv = argv
    f = (spec.split(":") + [""] * 8)[:8]
    work, load, setting, seed = f[0], f[1], f[2], int(f[3])
    fit = "both" if work.endswith("+") else work; work = work.rstrip("+")
    cap, warm, window, grace = float(f[4]) if f[4] else None, float(f[5] or S.WARM[work]), float(f[6] or S.WINDOW), float(f[7] or S.GRACE)
    load = load if load in S.LOADS else float(load)
    reqs = S.arrivals(work, load, seed, load_conv(), cap, warm + window + grace)
    s = A.build(setting, 2048, 4096, CACHING)
    pool, usable = s.kv_cache_manager.block_pool, s.kv_cache_manager.block_pool.get_num_free_blocks()
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(A.BLOCK, A.sha256)
    clock, rec, live, (a, b, c) = [0.0], S.Record(), {}, FIT[fit]
    preempt = s._preempt_request

    def preempt_(r, *x, **k):
        rec.lost.append((clock[0], r.num_computed_tokens)); return preempt(r, *x, **k)
    s._preempt_request = preempt_

    def submit(i):
        _, p, o = reqs[i]
        sp = A.SamplingParams(max_tokens=o); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
        live[str(i)] = A.Request(str(i), [1000 + i] * p, sp, None, block_hasher=hasher); s.add_request(live[str(i)])

    def step():
        out = s.schedule(); assert out.total_num_scheduled_tokens > 0, "stalled"
        n = list(out.num_scheduled_tokens.values()); one = sum(x == 1 for x in n)
        rec.steps.append((clock[0], one, sum(n) - one, len(s.waiting), len(s.running)))
        ids, toks = list(out.num_scheduled_tokens), []
        for r in ids:
            q = live[r]
            toks.append([] if q.is_prefill_chunk else [A.EOS_TOKEN_ID if q.num_output_tokens + 1 == reqs[int(r)][2] else 7])
        made = sum(map(len, toks)); clock[0] += step_s(one, sum(n) - one)
        s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        for r, t in zip(ids, toks):
            if t: rec.token(int(r), clock[0])
            if live[r].is_finished():
                rec.finished.add(int(r)); del live[r]

    def sleep(x): clock[0] += max(x, 1e-4)
    t = time.time()
    S.drive(reqs, rec, submit, step, lambda: bool(live), lambda: clock[0], sleep, warm, window, grace)
    done = sum(reqs[k][1] + reqs[k][2] - 1 for k in rec.finished) + sum(r.num_computed_tokens for r in live.values())
    assert CACHING or sum(x[1] + x[2] for x in rec.steps) == done + sum(x for _, x in rec.lost), "ledger"
    s.finish_requests(list(live), A_status()); assert pool.get_num_free_blocks() == usable, "blocks leaked after the cancel"
    return dict(job=spec, work=work, fit=fit, load=load, setting=setting, seed=seed, requests=len(reqs), cpu_s=round(time.time() - t, 1), **S.measure(reqs, rec, warm, window))


def A_status():
    from vllm.v1.request import RequestStatus
    return RequestStatus.FINISHED_ABORTED


if __name__ == "__main__":
    with Pool(4) as p:
        rows = p.map(run, sys.argv[4:], chunksize=1)
    old = json.load(open(sys.argv[3])) if os.path.exists(sys.argv[3]) else []
    json.dump([r for r in old if r["job"] not in {x["job"] for x in rows}] + rows, open(sys.argv[3], "w"))
    for r in rows:
        print(f"{r['job']:28} tok/s {r['tok_per_s']:5.0f} offered {r['offered_tok_per_s']:4.0f} arr {r['arrived']:3} ttft {r['ttft_mean']:5.1f} {r['ttft_p50']:5.1f} {r['ttft_p99']:5.1f} c{r['ttft_censored']} gap99 {r['gap_p99']*1000:4.0f} "
              f"pause {r['pause_max']:5.1f} c{r['pause_censored']} pre {r['preemptions']:3} rec {r['recomputed_pct']:4.1f}% wait {r['waiting_start']}>{r['waiting_end']} run {r['running_mean']:.0f} end {r['end']:.0f} cpu {r['cpu_s']}")
