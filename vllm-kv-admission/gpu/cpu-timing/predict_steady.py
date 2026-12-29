"""Predict the steady CPU runs: vLLM's real scheduler with a clock fitted to the CPU burst runs with caching off. No model, no timing.
usage (in vllm-kv-admission, after run.sh):
  work/venv/bin/python gpu/cpu-timing/predict_steady.py work/src BURST.jsonl OUT.json      fit per workload, factor by STEADY-PLAN.md, predict
  work/venv/bin/python gpu/cpu-timing/predict_steady.py work/src T4CHECK OUT.json          the T4's own clock and no stretch: must repeat the published replay"""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.getcwd()]
if sys.argv[1] != "steady":                      # worker processes start with the list set here, not with ours
    SRC, BURST, OUT = sys.argv[1:4]
    sys.argv = [sys.argv[0], "steady", SRC, "-"]
import admission as A  # noqa: E402
import judge, steady as S  # noqa: E402
from vllm.v1.request import RequestStatus  # noqa: E402
T4_TOKENS_PER_S = {"long": 492, "chat": 326}   # default, caching off, burst, mean of three sets


def run(a):
    work, seed, setting, on, (ca, cb, cc), k, block = a
    A.BLOCK = block
    warm, window, grace = S.WARM[work] * k, S.WINDOW * k, S.GRACE * k
    conv = json.load(open(os.path.join(HERE, os.environ.get("CHAT_SETS", "chat_windows.json"))))
    reqs = [(t * k, p, o) for t, p, o in S.arrivals(work, "above", seed, conv, horizon=S.WARM[work] + S.WINDOW + S.GRACE)]
    s = A.build(setting, 32768 // block, 4096, on)
    pool = s.kv_cache_manager.block_pool; usable = pool.get_num_free_blocks()
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(A.BLOCK, A.sha256)
    clock, rec, live, preempt = [0.0], S.Record(), {}, s._preempt_request

    def preempt_(r, *x, **kw):
        rec.lost.append((clock[0], r.num_computed_tokens)); return preempt(r, *x, **kw)
    s._preempt_request = preempt_

    def submit(i):
        _, p, o = reqs[i]
        sp = A.SamplingParams(max_tokens=o); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
        live[str(i)] = A.Request(str(i), [1000 + i] * p, sp, None, block_hasher=hasher); s.add_request(live[str(i)])

    def step():
        out = s.schedule(); n = list(out.num_scheduled_tokens.values()); one = sum(x == 1 for x in n)
        rec.steps.append((clock[0], one, sum(n) - one, len(s.waiting), len(s.running)))
        ids, toks = list(out.num_scheduled_tokens), []
        for r in ids:
            q = live[r]
            toks.append([] if q.is_prefill_chunk else [A.EOS_TOKEN_ID if q.num_output_tokens + 1 == reqs[int(r)][2] else 7])
        x = sum(map(len, toks)) if block == 16 else one      # the T4 clock was fitted per token produced, ours per one-token part
        clock[0] += ca + cb * x + cc * (sum(n) - x)
        s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        for r, t in zip(ids, toks):
            if t: rec.token(int(r), clock[0])
            if live[r].is_finished():
                rec.finished.add(int(r)); del live[r]

    def sleep(x): clock[0] += max(x, 1e-4)
    S.drive(reqs, rec, submit, step, lambda: bool(live), lambda: clock[0], sleep, warm, window, grace)
    s.finish_requests(list(live), RequestStatus.FINISHED_ABORTED); assert pool.get_num_free_blocks() == usable
    m = S.measure(reqs, rec, warm, window)
    return dict(work=work, seed=seed, setting=setting, caching=on, stretch=k, clock=[ca, cb, cc], **m)


if __name__ == "__main__":
    if BURST == "T4CHECK":
        C = {"long": (15.78e-3, 1.021e-3, 0.156e-3), "chat": (15.38e-3, 1.205e-3, 0.287e-3)}; K = {"long": 1, "chat": 1}; block = 16
    else:
        rows = [json.loads(l) for l in open(BURST)]; C, K, block = {}, {}, 32
        for w in ("long", "chat"):
            g = [r for r in rows if r["case"].startswith(w) and not r["caching"]]
            d = [r for r in g if r["setting"] == "default"]
            assert len(g) == 24 and all(r["replay_ok"] for r in g), "all four repetitions first"
            C[w] = judge.fit(g)
            K[w] = round(sum(r["seconds"] / (r["tokens"] / T4_TOKENS_PER_S[w]) for r in d) / len(d), 1)
        json.dump(K, open(os.path.join(HERE, "stretch.json"), "w"))
    print("clock (ms per step, one-token part, other token):", {w: [round(1000 * x, 3) for x in C[w]] for w in C}, "stretch", K)
    jobs = [(w, d, s, on, C[w], K[w], block) for w in ("chat", "long") for d in range(3) for on in (False, True) for s in ("default", "wm0.05")]
    with Pool(5) as p:
        out = p.map(run, jobs, chunksize=1)
    json.dump(out, open(OUT, "w"), indent=0)
    G = {(r["work"], r["seed"], r["setting"], r["caching"]): r for r in out}
    print("| Workload | Caching | Default tokens/s | 5% watermark, gain in each set | Mean | Dropped at stops, default (part is found again with caching on) |\n|---|---|---|---|---|---|")
    for w in ("chat", "long"):
        for on in (False, True):
            g = [100 * (G[w, d, "wm0.05", on]["tok_per_s"] / G[w, d, "default", on]["tok_per_s"] - 1) for d in range(3)]
            b = [G[w, d, "default", on] for d in range(3)]
            print(f"| {w} | {'on' if on else 'off'} | {sum(x['tok_per_s'] for x in b) / 3:.1f} | {', '.join(f'{x:+.1f}' for x in g)}% | {sum(g) / 3:+.1f}% | {sum(x['recomputed_pct'] for x in b) / 3:.1f}% |")
