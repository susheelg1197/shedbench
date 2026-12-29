"""Does the cost of cached context hold? Compares recorded prompt steps with the three forms of context_clock.py, fitted on caching-off runs only.
usage (in shedbench/vllm-kv-admission; needs numpy): python check_steps.py VLLM_SRC STEPS.txt [off]     names: ...-WORK-burstN-SETTING-sSEED, or main-sync-SETTING-1x-sSEED-n128 (caching off)"""
import json, os, re, statistics as st, sys; ARGS = list(sys.argv)
sys.path[:0] = [os.path.join(os.getcwd(), "gpu/prefix-caching"), os.getcwd()]
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(sys.argv[1])
import context_clock as C, held_clock as H  # noqa: E402
if __name__ == "__main__":
    from multiprocessing import Pool
    text, on = ARGS[2], len(ARGS) < 4
    runs = []
    for l in open(text):
        r = json.loads(l); m = re.search(r"(chat|long)-burst\d-(default|wm0\.0\d)-s(\d)", r["name"]); q = re.search(r"main-sync-(default|wm0\.05|full)-1x-s(\d)", r["name"])
        runs.append((r, (on, m[1], m[2], int(m[3])) if m else (on, os.environ["WORK"], q[1], int(q[2]))))
    with Pool(2) as p: J = sorted(set(C.TIMED) | {k for _, k in runs}); T = dict(p.map(C.job, J, chunksize=1)); U = dict(p.map(H.job, J, chunksize=1))
    for w in sorted({k[1] for _, k in runs}):
        print(f"\n{w}: ms recorded against ms expected, steps with prompt work")
        for form, held in [(f, h) for h in (False, True) for f in C.FORMS]:
            sec = H.clock(U, w, form)[1] if held else C.clock(T, w, form)[1]; cold, hot, tot = [], [], []
            for r, k in runs:
                if k[1] != w: continue
                g = T[k]; assert len(g) == r["steps"], (k, len(g), r["steps"]); a = b = 0
                for i, n, m, ms in r["prompt"]:
                    assert g[i][0] == n and sum(v for v, _ in g[i][1]) == m, (k, i)
                    e = 1e3 * sec([U[k][i] if held else g[i]]); (hot if any(c for _, c in g[i][1]) else cold).append((ms, e, m, sum(c for _, c in g[i][1]))); a += ms; b += e
                tot.append(a / b)
            s = lambda x: f"{len(x)} steps, recorded / expected {sum(y[0] for y in x) / sum(y[1] for y in x):.3f}, mean miss {st.mean(abs(y[0] - y[1]) for y in x):.0f} ms" if x else "none"
            print(f"  {form + (', held' if held else ''):22} no cached context: {s(cold)} | on cached context: {s(hot)}")
        h = sorted(hot, key=lambda y: y[2])
        for lo, hi in ((0, 64), (64, 256), (256, 1024), (1024, 9999)):
            x = [y for y in h if lo <= y[2] < hi]
            if x: print(f"    last form, {lo} to {hi} new tokens: {s(x)}, mean cached {st.mean(y[3] for y in x):.0f}")
