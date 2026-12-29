"""replay_stairs.py with the clock of ../prefix-caching/held_clock.py: adds the cost of cached context and of tokens held in memory. No model, no GPU.
usage (in vllm-kv-admission, after run.sh; needs numpy):
  python gpu/around-capacity/held_replay.py work/src check              the T4's chat runs at 0.85 and 1.0, caching off, replayed
  python gpu/around-capacity/held_replay.py work/src conv.csv OUT.json  36 sets per workload and load, caching on, three forms"""
import csv, json, multiprocessing as mp, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); CPU = os.path.join(HERE, "..", "cpu-timing"); sys.path[:0] = [os.path.join(HERE, "..", "prefix-caching"), CPU, os.getcwd()]
ARGS = list(sys.argv)
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(ARGS[1])
import held_clock as H  # noqa: E402
FORMS, SEC, NOW = H.C.FORMS, {}, [None, None]; LOADS = (.85, 1.0, 1.1, 1.2); W = ("default", "wm0.02", "wm0.05")
if __name__ == "__main__":
    sys.argv = ["x", "steady", ARGS[1], "-"]; CHECK = ARGS[2] == "check"
    text = open(os.path.join(CPU, "predict_steady.py")).read().split('if __name__ == "__main__":')[0]
    for a, b in (('"above"', "NOW[0]"), ("clock[0] += ca + cb * x + cc * (sum(n) - x)", "v = out.num_scheduled_tokens; clock[0] += SEC[work, NOW[1]]([(one, [(y, live[r].num_computed_tokens - y) for r, y in v.items() if y > 1], sum(live[r].num_computed_tokens for r, y in v.items() if y == 1) / 1e3)])"),
                 ('json.load(open(os.path.join(HERE, "chat_windows.json")))', 'json.load(open(os.path.join(CPU, "chat_windows.json")))' if CHECK else "WINDOWS")):
        assert text.count(a) == 1, a; text = text.replace(a, b)
    if not CHECK:
        R = [(int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(ARGS[2]))]; R = [x for x in R if x[1] > 0 and x[0] <= 3000]; WINDOWS = {str(k): R[k * 487:(k + 1) * 487] for k in range(36)}
    exec(text)
    KEEP = ("tok_per_s", "ttft_mean", "ttft_p50", "ttft_p99", "pause_max", "preemptions", "waiting_start", "waiting_end")

    def job(a):
        form, load, w, d, s, on = a; NOW[:] = load, form; r = run((w, d, s, on, (0, 0, 0), 1, 16))
        return dict(form=form, load=load, work=w, seed=d, setting=s, **{k: r[k] for k in KEEP})
    with mp.Pool(4) as p: T = dict(p.map(H.job, H.C.TIMED, chunksize=1))
    for w in H.C.REC:
        for f in FORMS: SEC[w, f] = H.clock(T, w, f)[1]
    if CHECK:
        M = {(r["load"], r["seed"], r["setting"]): r for r in map(json.loads, open(os.path.join(HERE, "..", "steady", "results", "chat.jsonl"))) if r["phase"] == "main" and r["load"] in ("below", "near") and r["setting"] in W}
        J = [(FORMS[0], *k[:1], "chat", *k[1:], False) for k in sorted(M)]
    else: J = [(f, l, w, d, s, True) for f in FORMS for l in LOADS for w in ("chat", "long") for d in range(36) for s in W]
    with mp.get_context("fork").Pool(6) as p: out = p.map(job, J, chunksize=2)
    if CHECK:
        for r in out:
            m = M[r["load"], r["seed"], r["setting"]]; print(f"{r['load']} {r['seed']} {r['setting']}: tokens/s {m['tok_per_s']:.1f}, {r['tok_per_s']:.1f} ({100 * (r['tok_per_s'] / m['tok_per_s'] - 1):+.1f}%) | first token {m['ttft_mean']:.2f}, {r['ttft_mean']:.2f} | stops {m['preemptions']}, {r['preemptions']}")
        sys.exit()
    json.dump(out, open(ARGS[3], "w")); G = {(r["form"], r["load"], r["work"], r["setting"], r["seed"]): r for r in out}
    iv = lambda x: (st.mean(x), 2.03 * st.stdev(x) / len(x) ** .5)
    print("| Load | Workload | Watermark | Form | Tokens/s | Mean first token, s | 99th percentile, s | Longest pause, s |\n|---|---|---|---|---|---|---|---|")
    for l in LOADS:
        for w in ("chat", "long"):
            for s in W[1:]:
                for f in FORMS:
                    b, x = ([G[f, l, w, q, d] for d in range(36)] for q in ("default", s)); g = iv([100 * (v["tok_per_s"] / u["tok_per_s"] - 1) for u, v in zip(b, x)]); q = lambda k: (st.mean(u[k] for u in b), *iv([v[k] - u[k] for u, v in zip(b, x)]))
                    t, p99, z = q("ttft_mean"), q("ttft_p99"), q("pause_max")
                    print(f"| {l} | {w} | {s[2:]} | {f} | {g[0]:+.2f}% ({g[0] - g[1]:+.2f} to {g[0] + g[1]:+.2f}) | {t[0]:.2f} {t[1]:+.3f} ({t[1] - t[2]:+.3f} to {t[1] + t[2]:+.3f}) | {p99[0]:.2f} {p99[1]:+.2f} | {z[0]:.2f} {z[1]:+.2f} |")
