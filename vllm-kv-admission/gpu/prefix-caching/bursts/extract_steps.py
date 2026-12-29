"""Reduces the step records of the bursts to a small text file. Runs on the GPU machine, between runs or after them.
usage: python extract_steps.py TRACES_DIR OUT.txt [name filter]
One JSON line per run: name; pure = {running requests: [steps, mean ms]}; prompt = [[step number, one-token parts, other tokens, ms], ...]"""
import collections, glob, gzip, json, os, sys
out = open(sys.argv[2], "w")
for f in sorted(glob.glob(sys.argv[1] + "/*.json.gz")):
    name = os.path.basename(f)[:-8]
    if len(sys.argv) > 3 and sys.argv[3] not in name: continue
    L = json.load(gzip.open(f, "rt")); L = L["steps"] if isinstance(L, dict) else L
    pure, prompt = collections.defaultdict(list), []
    for i, (a, b) in enumerate(zip(L, L[1:])):
        ms = 1e3 * (b[0] - a[0]); prompt.append([i, a[1], a[2], round(ms, 1)]) if a[2] else pure[a[1]].append(ms)
    out.write(json.dumps(dict(name=name, steps=len(L), pure={n: [len(v), round(sum(v) / len(v), 2)] for n, v in sorted(pure.items())}, prompt=prompt), separators=(",", ":")) + "\n")
