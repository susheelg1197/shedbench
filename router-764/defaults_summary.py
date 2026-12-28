#!/usr/bin/env python3
"""Launcher-default runs: half-open time, 503s and late requests in the 600 s after the first half-open."""
import json, glob, os, sys, collections
W = 600
G = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "defaults/*.json"))):
    try: d = json.load(open(f))
    except Exception: print("no result", os.path.basename(f)); continue
    if "error" in d: print("error", f); continue
    ho = d["t_half"]; name = os.path.basename(f)[:-5].rsplit("-", 1)[0]
    if ho is None: print("never tripped", os.path.basename(f)); continue
    cl = next((t for t, _, s in d["trans"] if s == "closed"), None)
    # seconds spent half-open, and until closed for good
    half = 0; last = None
    for t, _, s in d["trans"]:
        if s == "half_open": last = t
        elif last is not None: half += t - last; last = None
    end = max(o["t"] for o in d["reqs"])
    if last is not None: half += end - last
    x = [o for o in d["reqs"] if ho <= o["t"] < ho + W and o["i"] is not None]
    served = [o for o in x if o["srv"] == 1]
    first = next((t for t, _, s in d["trans"] if s == "open" and t > ho), None)
    G[name].append(dict(seed=d["seed"], back=None if cl is None else round(cl - ho), half=round(half), firstfail=first and round(first - ho), covered=round(min(end, ho + W) - ho),
        n=len(x), s503=sum(o["st"] == 503 for o in x), late=sum(o["late"] for o in x), failed=sum(not o["ok"] for o in x), onB=len(served),
        s503all=sum(o["st"] == 503 for o in d["reqs"] if o["t"] >= ho), run=round(end - ho), lag=d["lag_ms"]))
for k, v in G.items():
    print(k)
    for r in v: print("   ", r)
