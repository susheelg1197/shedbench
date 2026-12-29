"""context_steady.py with the clock of held_clock.py (cost of cached context and of tokens held in memory, three forms) and full reservation.
usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/prefix-caching/held_steady.py work/src
Same request sets and window as ../steady; no GPU, no model. Writes held_steady.json."""
import json, multiprocessing as mp, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STEADY = os.path.join(HERE, "..", "steady")
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(sys.argv[1])
sys.path[:0] = [HERE, STEADY, os.getcwd()]
import held_clock as H  # noqa: E402
C, A = H.C, H.A
SEC = {}


def run(a):
    import steady as S
    from vllm.v1.request import RequestStatus
    w, form, on, setting, d = a; sec = SEC[w, form]; warm, window, grace = S.WARM[w], S.WINDOW, S.GRACE
    reqs = S.arrivals(w, "above", d, json.load(open(os.path.join(STEADY, "chat_windows.json"))), None, warm + window + grace)
    s = A.build(setting, 2048, 4096, on); clock, rec, live, preempt = [0.0], S.Record(), {}, s._preempt_request
    A.init_none_hash(A.sha256); hasher = A.get_request_block_hasher(A.BLOCK, A.sha256)

    def preempt_(r, *x, **k): rec.lost.append((clock[0], r.num_computed_tokens)); return preempt(r, *x, **k)
    s._preempt_request = preempt_

    def submit(i):
        _, p, o = reqs[i]; sp = A.SamplingParams(max_tokens=o); sp.update_from_generation_config({}, A.EOS_TOKEN_ID)
        live[str(i)] = A.Request(str(i), [1000 + i] * p, sp, None, block_hasher=hasher); s.add_request(live[str(i)])

    def step():
        out = s.schedule(); v = out.num_scheduled_tokens; n = list(v.values()); one = sum(x == 1 for x in n); assert n
        rec.steps.append((clock[0], one, sum(n) - one, len(s.waiting), len(s.running)))
        clock[0] += sec([(one, [(x, live[r].num_computed_tokens - x) for r, x in v.items() if x > 1], sum(live[r].num_computed_tokens for r, x in v.items() if x == 1) / 1e3)]); ids = list(v)
        toks = [[] if live[r].is_prefill_chunk else [A.EOS_TOKEN_ID if live[r].num_output_tokens + 1 == reqs[int(r)][2] else 7] for r in ids]
        s.update_from_output(out, A.ModelRunnerOutput(req_ids=ids, sampled_token_ids=toks, logprobs=None, prompt_logprobs_dict={}, pooler_output=[]))
        for r, t in zip(ids, toks):
            if t: rec.token(int(r), clock[0])
            if live[r].is_finished(): rec.finished.add(int(r)); del live[r]

    def sleep(x): clock[0] += max(x, 1e-4)
    S.drive(reqs, rec, submit, step, lambda: bool(live), lambda: clock[0], sleep, warm, window, grace)
    s.finish_requests(list(live), RequestStatus.FINISHED_ABORTED); m = S.measure(reqs, rec, warm, window)
    return dict(work=w, form=form, caching=on, setting=setting, seed=d, **{k: m[k] for k in ("tok_per_s", "ttft_mean", "preemptions", "recomputed_pct", "pause_max")})


if __name__ == "__main__":
    with mp.Pool(4) as p: T = dict(p.map(H.job, C.TIMED, chunksize=1))
    for w in C.REC:
        for f in C.FORMS: SEC[w, f] = H.clock(T, w, f)[1]
    J = [(w, f, on, s, d) for w in C.REC for f in C.FORMS for on in (False, True) for s in ("default", "wm0.02", "wm0.05", "full") for d in range(3)]
    with mp.get_context("fork").Pool(4) as p: out = p.map(run, J, chunksize=1)
    json.dump(out, open(os.path.join(HERE, "held_steady.json"), "w"), indent=0, default=float); G = {(r["work"], r["form"], r["caching"], r["setting"], r["seed"]): r for r in out}
    print("| Workload | Caching | Form | Default tokens/s, each set | Stops, default | Gain at 2% | Gain at 5% | Full reservation |\n|---|---|---|---|---|---|---|---|")
    for w in C.REC:
        for on in (False, True):
            for f in C.FORMS:
                b = [G[w, f, on, "default", d] for d in range(3)]; o = []
                for s in ("wm0.02", "wm0.05", "full"):
                    g = [100 * (G[w, f, on, s, d]["tok_per_s"] / b[d]["tok_per_s"] - 1) for d in range(3)]; o.append(f"{st.mean(g):+.1f}% ({', '.join(f'{x:+.1f}' for x in g)})")
                print(f"| {w} | {'on' if on else 'off'} | {f} | {', '.join(f'''{x['tok_per_s']:.0f}''' for x in b)} | {', '.join(str(x['preemptions']) for x in b)} | {' | '.join(o)} |")
