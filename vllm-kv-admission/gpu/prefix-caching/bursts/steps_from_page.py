"""Step times read off the Colab page (STEPROWS) -> STEPS.txt; step numbers and token counts come from the replay and must match the checksum.
usage (in vllm-kv-admission): python steps_from_page.py VLLM_SRC SESSION_LOG STEPS.txt"""
import json, os, re, sys
A = list(sys.argv); sys.path[:0] = [os.path.join(os.getcwd(), "gpu/prefix-caching"), os.getcwd()]
if __name__ == "__main__": os.environ["XK"] = os.path.abspath(A[1])
import held_clock as H  # noqa: E402
if __name__ == "__main__":
    from multiprocessing import Pool
    rows = {}
    def strings(x):
        if isinstance(x, str): yield x
        elif isinstance(x, (dict, list)):
            for v in (x.values() if isinstance(x, dict) else x): yield from strings(v)
    for line in open(A[2]):
        if "STEPROWS name steps" not in line: continue
        for s in strings(json.loads(line)):
            i = s.find('[\n  "STEPROWS name steps')
            if i < 0: continue
            for v in json.JSONDecoder().raw_decode(s[i:])[0][1:]:
                if v[0] == "+": rows[k][1].extend(map(int, v[1:].split(",")))
                else: k, *z = v.split(); rows[k] = [list(map(int, z)), []]
    key = lambda k: (lambda m: (True, m[1], m[2], int(m[3])))(re.fullmatch(r"(chat|long)-burst\d-(default|wm0\.0\d)-s(\d)", k))
    with Pool(3) as p: T = dict(p.map(H.job, sorted({key(k) for k in rows}), chunksize=1))
    with open(A[3], "w") as f:
        for k, ((steps, count, check), ms) in rows.items():
            g = T[key(k)]; q = [(i, n, sum(x for x, _ in c)) for i, (n, c, _) in enumerate(g) if c]
            assert len(g) == steps and len(q) == count == len(ms) and sum((i + 1) * (7 * n + m) for i, n, m in q) % 1000003 == check, k
            f.write(json.dumps(dict(name="bursts-" + k, steps=steps, prompt=[[*a, b] for a, b in zip(q, ms)]), separators=(",", ":")) + "\n")
    print(len(rows), "runs, step numbers and tokens equal the replay")
