"""How well does a request limit tuned on one set of requests do on another? Replay only, prefix caching on, blocks of 32 tokens, time modelled.
12 fresh sets per workload, bursts of 128. For each set the best limit (16 to 60, step 2) is found, then used on every other set and compared with an untuned 5% watermark.
usage (in vllm-kv-admission, after run.sh): work/venv/bin/python gpu/cpu-timing/limits_transfer.py work/src gpu/around-capacity/timed/chat_sets.json OUT.json"""
import json, os, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.getcwd())
if __name__ == "__main__":
    os.environ["XT"] = json.dumps(sys.argv[1:4])
SRC, F, OUT = json.loads(os.environ["XT"])
sys.argv = [sys.argv[0], SRC, "/tmp"]
import round3_expect as R  # noqa: E402
A = R.A
CLOCK = dict(chat=(26.8, 2.54, 1.27), long=(27.9, 2.34, 1.19))      # ms: STEADY-PREDICTED.md
LIMITS = [f"seqs{n}" for n in range(16, 61, 2)]
IDS = [str(n) for n in range(100, 112)]


def job(a):
    w, i, reqs, s = a
    A.BLOCK = 32
    r = A.simulate(s, [(0, p, o, o) for p, o in reqs], blocks=1024, max_len=4096, prefix_caching=True)
    k = CLOCK[w]; out = sum(o for _, o in reqs)
    return w, i, s, (k[0] * r["steps"] + k[1] * out + k[2] * (r["scheduled"] - out)) / 1000, r["preemptions"]


if __name__ == "__main__":
    chat = json.load(open(F)); assert sorted(chat) == IDS
    Q = {("chat", i): [tuple(x) for x in chat[i][:128]] for i in IDS} | {("long", i): R.requests("long", int(i), 128) for i in IDS}
    T, N = {}, {}
    with Pool(5) as p:
        for w, i, s, t, n in p.imap_unordered(job, [(w, i, q, s) for (w, i), q in Q.items() for s in ("default", "wm0.02", "wm0.05", *LIMITS)], chunksize=2):
            T[w, i, s] = t; N[w, i, s] = n
    json.dump([[*k, v, N[k]] for k, v in sorted(T.items())], open(OUT, "w"))
    g = lambda w, i, s: 100 * (T[w, i, "default"] / T[w, i, s] - 1)
    best = {(w, i): max(LIMITS, key=lambda s: g(w, i, s)) for w, i in Q}
    say = lambda x: f"mean {st.mean(x):+.1f}, median {st.median(x):+.1f}, {min(x):+.1f} to {max(x):+.1f} ({len(x)})"
    for w in CLOCK:
        print(f"\n{w}: best limits {[int(best[w, i][4:]) for i in IDS]}")
        for s in ("wm0.02", "wm0.05"): print(f"  {s} against the default, %: {say([g(w, i, s) for i in IDS])}")
        print(f"  best limit, tuned on the same set, %: {say([g(w, i, best[w, i]) for i in IDS])}")
        for v in CLOCK:
            d = [g(w, j, best[v, i]) - g(w, j, "wm0.05") for i in IDS for j in IDS if v != w or i != j]
            print(f"  limit tuned on another {v} set, points ahead of 5%: {say(d)}; ahead in {sum(x > 0 for x in d)}; against the default, %: {say([g(w, j, best[v, i]) for i in IDS for j in IDS if v != w or i != j])}")
