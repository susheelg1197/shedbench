#!/usr/bin/env python3
"""Did other CPU work (14:04-14:14, run time 0-600 s) disturb the default runs?
For requests that found a free slot the first token is due 0.5 s after dispatch, so
(ttft - 0.5) is harness + router delay. Compare it early (t < 600 s) and late, and per set."""
import json, glob, statistics as st, sys
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]
for folder in sys.argv[1:] or ["defaults-first-set", "defaults"]:
    e, l, lag = [], [], []
    for f in glob.glob(folder + "/*.json"):
        try: d = json.load(open(f))
        except Exception: continue
        lag.append(d["lag_ms"])
        for o in d["reqs"]:
            if o["ok"] and o["ttft"] < 1.5: (e if o["t"] < 600 else l).append((o["ttft"] - .5) * 1000)
    print(f"{folder}: runs {len(lag)}, max event-loop lag {max(lag)} ms")
    for n, v in (("t<600 s", e), ("t>=600 s", l)): print(f"   {n}: n {len(v)} extra delay ms median {st.median(v):.0f} p99 {q(v,.99):.0f} max {max(v):.0f}")
