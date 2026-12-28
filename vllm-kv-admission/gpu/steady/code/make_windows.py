"""Five code windows of 128 requests, prompts up to 3,000 tokens, no overlap. python make_windows.py code TRACE.csv > windows_code.json"""
import csv, json, random, sys
R = [(int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(sys.argv[-1]))]
R = [x for x in R if x[1] > 0 and x[0] + 4096 <= 16384]
W, spans, k = {}, [], 0
while len(W) < 5:
    a = random.Random(f"code-{k}").randrange(len(R) - 512); out, i = [], a
    while len(out) < 128:
        if R[i][0] <= 3000 and sum(R[i]) <= 4096: out.append(list(R[i]))
        i += 1
    if all(i <= c or a >= d for c, d in spans): W[str(k)] = out; spans.append((a, i))
    k += 1
print(spans, file=sys.stderr); print(json.dumps(W, separators=(",", ":")))
