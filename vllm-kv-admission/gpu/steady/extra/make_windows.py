"""Chat windows for the extra seeds, by the rule of seeds 0-2 and 99, skipping any window that overlaps an earlier one.
python make_windows.py TRACE.csv > windows_extra.json"""
import csv, json, pathlib, random, sys
R = [(int(r["ContextTokens"]), int(r["GeneratedTokens"])) for r in csv.DictReader(open(sys.argv[1]))]
R = [x for x in R if x[1] > 0 and x[0] + 4096 <= 16384]
at = lambda k: random.Random(f"conv-{k}").randrange(len(R) - 512)
def win(k):
    out, i = [], at(k)
    while len(out) < 640:
        if R[i][0] <= 3000: out.append(list(R[i]))
        i += 1
    return out, (at(k), i)
old = json.load(open(pathlib.Path(__file__).parent.parent / "chat_windows.json"))
assert all(win(k)[0] == v for k, v in old.items()), "the rule must reproduce the old windows"
spans = {k: win(k)[1] for k in old}
print("old spans", spans, file=sys.stderr)
new, k = {}, 3
while len(new) < 5:
    w, (a, b) = win(k) if at(k) + 760 < len(R) else (None, (0, 10 ** 9))
    hit = [j for j, (c, d) in spans.items() if a < d and c < b]
    print(k, (a, b), "overlaps " + ",".join(hit) if hit else "used", file=sys.stderr)
    if not hit:
        new[str(k)] = w; spans[str(k)] = (a, b)
    k += 1
print(json.dumps(new, separators=(",", ":")))
