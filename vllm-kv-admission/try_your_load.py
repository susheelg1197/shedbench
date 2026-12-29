"""Would holding back a little cache help your vLLM server? Try it on your own load, without a GPU.

    SETUP_ONLY=1 bash run.sh                      # once: fetches vLLM's scheduler, about 1 GB
    work/venv/bin/python try_your_load.py LOAD.csv --cache-tokens 262144

LOAD.csv has a header and one line per request: arrival_s,prompt_tokens,output_tokens
--cache-tokens is the "GPU KV cache size" in tokens that vLLM logs when it starts.
Stops and repeated work come from vLLM's real scheduler. Times are MODELLED. The built-in clock is a table of recorded
step times of a 1.5B model on a Tesla T4 (t4_steps.json). For your own server give --clock BASE,ROW,PROMPT:
step = BASE + ROW x (requests that got a token) + PROMPT x (prompt tokens computed), in ms.
Checked: stops and steps equal 24 of 24 earlier runs of ours. The modelled gain of 5% in the timed GPU bursts
(caching off) is 6.2% on chat (measured 6.4%) and 4.5% on long answers (measured 5.5%), so read it as rough.
With caching on, against 36 timed GPU bursts: 5% gives 1.5% on chat (measured 1.2%) and 1.8% on long answers (2.5%),
2% gives 2.3% (1.8%) and 2.8% (3.0%). The median first token was up to 4 s off, so time that yourself.
A straight-line clock can be wrong by several points: real step times have jumps, and short recomputes are cheap.
Limits: every prompt is treated as different, no draft tokens, full attention, synchronous scheduling,
and clients that do not wait for one answer before sending the next request."""
import argparse, csv, json, os, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
T4 = json.load(open(os.path.join(HERE, "t4_steps.json")))
MARKS = (0, 0.02, 0.05, 0.1)


def options():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("load"); p.add_argument("--cache-tokens", type=int, required=True)
    p.add_argument("--no-prefix-caching", action="store_true", help="if your server runs with caching off")
    p.add_argument("--max-num-seqs", type=int, default=256)
    p.add_argument("--max-num-batched-tokens", type=int, default=8192)
    p.add_argument("--clock", help="BASE,ROW,PROMPT in ms; without it: recorded T4 steps")
    p.add_argument("--vllm", default=os.path.join(HERE, "work", "src"), help=argparse.SUPPRESS)
    p.add_argument("--json", help="also write the numbers to this file")
    return p.parse_args()


def read(path):
    rows = []
    with open(path, newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            try:
                t, p, o = float(r["arrival_s"]), int(float(r["prompt_tokens"])), int(float(r["output_tokens"]))
            except (KeyError, TypeError, ValueError):
                sys.exit(f"{path}, line {n}: need arrival_s,prompt_tokens,output_tokens as numbers, got {dict(r)}")
            if p < 1 or o < 1: sys.exit(f"{path}, line {n}: prompt and output need at least 1 token")
            rows.append((t, p, o))
    if not rows: sys.exit(f"{path} has no requests")
    rows.sort(key=lambda r: r[0]); t0 = rows[0][0]      # requests with the same time keep the order of the file
    return [(t - t0, p, o) for t, p, o in rows]


def cost(clock, one, rest, pieces=()):
    """Seconds of a step. clock: (base, row, prompt), or ("t4", times the fixed part, times the prompt part).
    pieces: (new tokens, tokens already in the cache before them) of every request that has more than one new token."""
    if clock[0] != "t4": return (clock[0] + clock[1] * one + clock[2] * rest) / 1000
    F, P = T4["running"], T4["prompt_cost"]; top = len(F) - 1
    ms = (F[one] if one <= top else F[top] + (F[top] - F[top - 50]) / 50 * (one - top)) + (clock[1] - 1) * F[1]
    if pieces:
        looks = sum(v * v / 2 + v * c for v, c in pieces) / 1000; big = one + rest > 128
        ms += clock[2] * max(0, P[0] * rest + P[1] * looks + P[2] * len(pieces) + big * (P[3] + P[4] * one))
    return ms / 1000


def quiet():
    os.dup2(os.open(os.devnull, os.O_WRONLY), 2)      # vLLM's start-up warnings; errors still reach the main program


def replay(job):
    mark, clock, o, reqs = job
    sys.argv = ["admission.py", "try", o["vllm"], "-"]; sys.path.insert(0, HERE)
    import admission as A
    longest = max(p + n for _, p, n in reqs) + 1
    A.OPT["max_position_embeddings"] = max(longest, A.MAX_LEN)
    blocks = o["cache_tokens"] // A.BLOCK
    s = A.build(f"wm{mark}" if mark else "default", blocks, max(longest, A.MAX_LEN), not o["no_prefix_caching"])
    s.max_num_scheduled_tokens = o["max_num_batched_tokens"]; s.max_num_running_reqs = o["max_num_seqs"]
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(A.BLOCK, A.sha256)
    now = 0.0; i = 0; live, first, last, gap, stops, work, queued, steps = {}, {}, {}, {}, 0, 0, 0, 0
    while i < len(reqs) or live:
        if not live: now = max(now, reqs[i][0])
        while i < len(reqs) and reqs[i][0] <= now:
            t, p, n = reqs[i]
            sp = A.SamplingParams(max_tokens=n); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
            r = A.Request(str(i), [1000 + (i * 7919 + k * k % 9973 + k) % 40000 if k else 1000 + i % 49000 for k in range(p)], sp, None, block_hasher=hasher)
            live[str(i)] = r; s.add_request(r); i += 1
        out = s.schedule(); n = out.num_scheduled_tokens
        if not out.total_num_scheduled_tokens: raise RuntimeError("the scheduler stopped: a request does not fit; raise --cache-tokens")
        ids, toks = list(n), []
        for rid in ids:
            r = live[rid]
            toks.append([] if r.is_prefill_chunk else [A.EOS_TOKEN_ID if r.num_output_tokens + 1 == reqs[int(rid)][2] else 7 + (int(rid) * 31 + r.num_output_tokens * 7919) % 40000])
        made = sum(map(len, toks)); total = sum(n.values()); work += total; steps += 1; queued += bool(len(s.waiting))
        one = made if clock[0] != "t4" else sum(x == 1 for x in n.values()); now += cost(clock, one, total - one, [(x, live[k].num_computed_tokens - x) for k, x in n.items() if x > 1])
        s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        for rid, t in zip(ids, toks):
            if t:
                first.setdefault(rid, now); gap[rid] = max(gap.get(rid, 0), now - last.get(rid, now)); last[rid] = now
            if live[rid].is_finished(): stops += live.pop(rid).num_preemptions
    q = lambda v, x: sorted(v)[min(len(v) - 1, int(x * len(v)))]
    wait = [first[str(k)] - r[0] for k, r in enumerate(reqs)]; need = sum(p + n - 1 for _, p, n in reqs)
    return dict(watermark=mark, clock=clock, stops=stops, repeated_pct=100 * (work - need) / need, tok_s=sum(r[2] for r in reqs) / now, steps=steps,
                queue_pct=100 * queued / steps, first_token_p50=q(wait, .5), first_token_p90=q(wait, .9), longest_pause_p99=q(gap.values(), .99))


def main():
    o = vars(options()); reqs = read(o["load"])
    if not os.path.isdir(o["vllm"]): sys.exit("run `SETUP_ONLY=1 bash run.sh` first")
    if o["clock"]:
        try: mine = tuple(float(x) for x in o["clock"].split(",")); assert len(mine) == 3 and min(mine) >= 0 and sum(mine) > 0
        except (ValueError, AssertionError): sys.exit("--clock needs three numbers, for example 15.38,1.205,0.287")
    if o["cache_tokens"] < max(p + n for _, p, n in reqs) + 32: sys.exit("the longest request alone does not fit in --cache-tokens")
    if o["clock"]: clocks = {"your clock": mine, "steps cost 3x": (3 * mine[0], *mine[1:]), "prompt tokens cost 3x": (*mine[:2], 3 * mine[2])}
    else: clocks = {"recorded T4 steps": ("t4", 1, 1), "steps cost 3x": ("t4", 3, 1), "prompt tokens cost 3x": ("t4", 1, 3)}
    with Pool(min(6, os.cpu_count() or 1), initializer=quiet) as pool:
        R = pool.map(replay, [(m, c, o, reqs) for c in clocks.values() for m in MARKS], chunksize=1)
    G = {(r["clock"], r["watermark"]): r for r in R}; name, c0 = next(iter(clocks.items())); d = G[c0, 0]
    print(f"\n{len(reqs)} requests, {o['cache_tokens']:,} cache tokens, prefix caching {'off' if o['no_prefix_caching'] else 'on'}. Times are modelled ({name}).\n")
    print("| Watermark | Stops | Repeated work | Tokens/s | Change | First token, median | 90th percentile | Longest pause, 99th percentile | Change if " + " | if ".join(list(clocks)[1:]) + " |")
    print("|---" * 10 + "|")
    ch = lambda c, m: 100 * (G[c, m]["tok_s"] / G[c, 0]["tok_s"] - 1)
    for m in MARKS:
        r = G[c0, m]; x = [f"{ch(c, m):+.1f}%" if m else "" for c in clocks.values()]
        print(f"| {m:g} | {r['stops']} | {r['repeated_pct']:.1f}% | {r['tok_s']:.0f} | {x[0]} | {r['first_token_p50']:.1f} s | {r['first_token_p90']:.1f} s | {r['longest_pause_p99']:.1f} s | {x[1]} | {x[2]} |")
    small = [ch(c, m) for c in clocks.values() for m in (0.02, 0.05)]
    print()
    if not d["stops"]: print("No request was stopped, so a watermark has nothing to save here. Leave the default.")
    elif min(small) > 1: print("2 and 5% help under all three clocks. Worth a timed test on your server; check the first token too.")
    elif max(small) < 1: print("2 and 5% gain less than 1% under all three clocks. Leave the default, unless long pauses are your problem.")
    else: print("The answer depends on the clock. Measure your own step times, or time it on your server.")
    if o["json"]: json.dump(R, open(o["json"], "w"), indent=1)


if __name__ == "__main__": main()
