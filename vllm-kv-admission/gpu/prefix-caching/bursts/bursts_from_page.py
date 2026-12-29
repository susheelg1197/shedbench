"""Rows of results_bursts.jsonl read from the Colab page, taken out of this session's log, so nothing is typed by hand.
usage: python bursts_from_page.py SESSION_LOG OUT.jsonl   (page_read.js is what runs in the page)"""
import json, sys
MARK = "BURSTROWS phase setting"; rows = {}; twice = 0
def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, (dict, list)):
        for v in (x.values() if isinstance(x, dict) else x): yield from strings(v)
for line in open(sys.argv[1]):
    if MARK not in line: continue
    for s in strings(json.loads(line)):
        i = s.find('[\n  "' + MARK)
        if i < 0: continue
        try: arr, _ = json.JSONDecoder().raw_decode(s[i:])
        except json.JSONDecodeError: print("a cut-off read was skipped"); continue
        names = arr[0].split()[1:]
        for a in arr[1:]:
            v = json.loads(a); assert len(v) == len(names), a
            r = dict(zip(names, v)); r["env"] = dict(gpu=r.pop("gpu"), running_settings=dict(prefix_caching=r.pop("prefix_caching"), async_scheduling=r.pop("async_scheduling"), watermark=r.pop("watermark"))); r["source"] = "page"
            k = (r["work"], r["seed"], r["setting"], r["load"], r["at"])
            if k in rows: assert rows[k] == r, ("read twice, not equal", k); twice += 1
            rows[k] = r
open(sys.argv[2], "w").write("".join(json.dumps(r) + "\n" for r in sorted(rows.values(), key=lambda r: r["at"])))
print(len(rows), "rows,", twice, "read twice and equal")
