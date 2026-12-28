"""Replay of the load in llm-d router #5760 on vLLM's real scheduler with a modelled clock. No GPU, no model.
usage (in vllm-kv-admission): VENV/python replay.py VLLM_SRC OUT.json TRACES [a b c budget]"""
import heapq, json, os, random, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__": os.environ["XL"] = json.dumps(sys.argv[1:])
SRC, OUT, N, *K = json.loads(os.environ["XL"])
a, b, c, BUDGET = [float(x) for x in K] if K else (20e-3, 1e-3, 0.14e-3, 2048)
sys.argv = [sys.argv[0], "steady", SRC, "-"]
import admission as A  # noqa: E402
A.BLOCK = 16; A.OPT["max_position_embeddings"] = 32768
BLOCKS = 5120


def trace(seed, sessions=30, turns=4):
    r = random.Random(seed); t, out = 0.0, []
    for s in range(sessions):
        t += r.expovariate(0.2)
        T, p, last = [], r.randint(6000, 10000), 0
        for k in range(turns):
            if k: p = round((p + last) * r.uniform(1.1, 1.3))
            last = r.randint(512, 1024); T.append((p, last, r.expovariate(0.5)))
        out.append((t, T))
    return out


def run(job):
    seed, mark = job
    W = trace(seed); E = []
    for _ in range(2):
        s = A.build(f"wm{mark}" if mark else "default", BLOCKS, 32768, True)
        s.max_num_scheduled_tokens = int(BUDGET); E.append(dict(s=s, live={}, t=0.0))
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(16, A.sha256)
    ev = [(t, i, 0) for i, (t, _) in enumerate(W)]; heapq.heapify(ev)
    home, text, sent, first, last_tok, gap, done, prompt = {}, {}, {}, {}, {}, {}, {}, {}
    stops = steps = 0
    def free(e): return e["s"].kv_cache_manager.block_pool.get_num_free_blocks() / BLOCKS
    while ev or any(e["live"] for e in E):
        busy = [e for e in E if e["live"]]
        e = min(busy, key=lambda x: x["t"]) if busy else None
        if ev and (e is None or ev[0][0] <= e["t"]):
            t, i, k = heapq.heappop(ev); p, o, _ = W[i][1][k]
            old = text.get(i, []); fill = random.Random(f"{seed}-{i}-{k}")
            body = old + [fill.randrange(1000, 50000) for _ in range(p - len(old))]
            q = [len(x["s"].waiting) for x in E]; hi, lo = max(q), min(q)
            score = [2 * ((hi - q[j]) / (hi - lo) if hi > lo else 1) + 2 * free(E[j]) + 3 * (len(old) / p if home.get(i) == j else 0) + 1e-6 * fill.random() for j in (0, 1)]
            j = score.index(max(score)); home[i] = j; x = E[j]
            if not x["live"]: x["t"] = max(x["t"], t)
            sp = A.SamplingParams(max_tokens=o); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
            rid = f"{i}.{k}"; q_ = A.Request(rid, body, sp, None, block_hasher=hasher)
            x["live"][rid] = q_; x["s"].add_request(q_); sent[rid] = t; prompt[rid] = body
            continue
        s, live = e["s"], e["live"]
        out = s.schedule(); assert out.total_num_scheduled_tokens > 0, "stalled"
        n = out.num_scheduled_tokens; ids, toks = list(n), []
        for r in ids:
            q = live[r]; i, k = map(int, r.split("."))
            toks.append([] if q.is_prefill_chunk else [A.EOS_TOKEN_ID if q.num_output_tokens + 1 == W[i][1][k][1] else 100 + (q.num_output_tokens * 7919 + i * 31 + k) % 40000])
        made = sum(map(len, toks)); steps += 1
        e["t"] += a + b * made + c * (sum(n.values()) - made)
        s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        for r, x in zip(ids, toks):
            if x:
                first.setdefault(r, e["t"]); gap[r] = max(gap.get(r, 0), e["t"] - last_tok.get(r, e["t"])); last_tok[r] = e["t"]
            q = live[r]
            if q.is_finished():
                i, k = map(int, r.split(".")); done[r] = e["t"]; stops += q.num_preemptions
                text[i] = prompt.pop(r) + list(q.output_token_ids); del live[r]
                if k + 1 < len(W[i][1]): heapq.heappush(ev, (e["t"] + W[i][1][k][2], i, k + 1))
    P = lambda v, x: sorted(v)[min(len(v) - 1, int(x * len(v)))]
    tt = [first[r] - sent[r] for r in sent]; ee = [done[r] - sent[r] for r in sent]
    return dict(seed=seed, mark=mark, stops=stops, steps=steps, tok_s=sum(o for _, T in W for _, o, _ in T) / (max(done.values()) - min(sent.values())),
                ttft_p50=P(tt, .5), ttft_p90=P(tt, .9), e2e_p90=P(ee, .9), e2e_mean=sum(ee) / len(ee), gap_p99=P(list(gap.values()), .99))


if __name__ == "__main__":
    M = (0, 0.02, 0.05, 0.1); J = [(s, m) for s in range(int(N)) for m in M]
    with Pool(6) as p: R = p.map(run, J, chunksize=1)
    json.dump(dict(clock=[a, b, c, BUDGET], rows=R), open(OUT, "w"), indent=0)
    G = {(r["seed"], r["mark"]): r for r in R}; n = int(N)
    for m in M:
        x = [G[s, m] for s in range(n)]; av = lambda k: sum(r[k] for r in x) / n
        g = sorted(100 * (G[s, m]["tok_s"] / G[s, 0]["tok_s"] - 1) for s in range(n)); mu = sum(g) / n
        se = (sum((y - mu) ** 2 for y in g) / max(n - 1, 1) / n) ** .5
        e = sum(100 * (G[s, m]["e2e_p90"] / G[s, 0]["e2e_p90"] - 1) for s in range(n)) / n
        print(f"{m:4} stops {av('stops'):5.2f} tok/s {av('tok_s'):5.0f} change {mu:+.2f}% +-{1.96*se:.2f} (min {g[0]:+.1f} max {g[-1]:+.1f}) ttft50 {av('ttft_p50'):.1f} ttft90 {av('ttft_p90'):.1f} e2e90 {av('e2e_p90'):.1f} ({e:+.1f}%) gap99 {av('gap_p99'):.2f}")
