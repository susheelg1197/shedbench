"""replay_stairs.py priced with the clock of ../prefix-caching/held_clock.py (cached context and held tokens cost time), three forms. Caching on.
usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/async/held_async.py work/src conv.csv OUT.json"""
import json, multiprocessing as mp, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "prefix-caching"), os.getcwd()]; ARGS = list(sys.argv)
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(ARGS[1])
import held_clock as H  # noqa: E402
if __name__ == "__main__":
    os.environ["AS"] = json.dumps([ARGS[1], ARGS[2], ARGS[3]]); SEC = {}
    text = open(os.path.join(HERE, "replay_stairs.py")).read().split('if __name__ == "__main__":')[0]
    for a, b in (("sec += step_s(w, one, n - one) if n else 0", "sec += PRICE(w, one, o.num_scheduled_tokens, live) if n else 0"), ("steps = tokens = sec = 0", "steps = tokens = 0; sec = ZERO.copy()"), ("seconds=sec", "seconds=list(map(float, sec))")):
        assert text.count(a) == 1, a; text = text.replace(a, b)
    import numpy as np
    ZERO = np.zeros(3)
    def PRICE(w, one, v, live):
        q = [(one, [(x, live[r].num_computed_tokens - x) for r, x in v.items() if x > 1], sum(live[r].num_computed_tokens for r, x in v.items() if x == 1) / 1e3)]
        return np.array([SEC[w, f](q) for f in H.C.FORMS])
    exec(text)
    with mp.Pool(4) as p: T = dict(p.map(H.job, H.C.TIMED, chunksize=1))
    for w in H.C.REC:
        for f in H.C.FORMS: SEC[w, f] = H.clock(T, w, f)[1]
    RULES = ("default", "wm0.02", "wm0.05", "full")
    with mp.get_context("fork").Pool(6) as p: rows = p.map(job, [(w, d, r, True, k) for w in ("chat", "long") for d in range(36) for k in (1, 2) for r in RULES], chunksize=2)
    json.dump(rows, open(ARGS[3], "w")); G = {(r["work"], r["seed"], r["setting"], r["depth"]): r for r in rows}
    print("| Workload | Setting | Form | Gain, async off | async on (vLLM's default) |\n|---|---|---|---|---|")
    for w in ("chat", "long"):
        for s in RULES[1:]:
            for i, f in enumerate(H.C.FORMS):
                o = []
                for k in (1, 2):
                    g = [100 * (G[w, d, "default", k]["seconds"][i] / G[w, d, s, k]["seconds"][i] - 1) for d in range(36)]; h = 2.03 * st.stdev(g) / 6; o.append(f"{st.mean(g):+.1f}% ({st.mean(g) - h:+.1f} to {st.mean(g) + h:+.1f})")
                print(f"| {w} | {s} | {f} | {' | '.join(o)} |")
