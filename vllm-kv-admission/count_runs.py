"""How many of the CPU scheduler runs differ? The default and the watermark ignore max_tokens, and some rounds repeat cells, so the four
files hold repeats. Two runs count as one if steps, scheduled tokens, stops, largest batch, tokens per step and mean wait are all the same."""
import json
R = [r for f in ("grid", "round2", "trace_round", "cap_round") for r in json.load(open(f + ".json"))]
sig = lambda r: (r["steps"], r["scheduled"], r["preemptions"], r["max_running"], round(r["tok_per_step"], 6), round(r["wait_mean"], 6))
off, on = ({sig(r) for r in R if bool(r.get("pc")) == c} for c in (False, True))
print(len(R), "runs;", len(off), "different ones with prefix caching off,", len(on), "with it on,", len(off) + len(on), "together")
