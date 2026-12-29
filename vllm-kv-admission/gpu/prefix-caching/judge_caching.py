"""Judge C1-C9 of PLAN-GPU.md. usage: python judge_caching.py results_caching.jsonl RESULTS_WITH_CACHING_OFF.jsonl"""
import json, sys
load = lambda p: [json.loads(x) for x in open(p) if x.strip()]
ok = lambda r: r["lengths_ok"] and r["ledger_ok"] and r["preemptions_run"] == r["preemptions_vllm_metric"] and "T4" in r["env"]["gpu"]
on = {(r["work"], r["setting"], r["seed"]): r for r in load(sys.argv[1]) if r["phase"] == "caching" and r["load"] == "above" and ok(r) and r["env"]["running_settings"]["prefix_caching"]}
off = {(r["work"], r["setting"], r["seed"]): r for r in load(sys.argv[2]) if r["phase"] == "main" and r["load"] == "above" and ok(r) and not r["env"]["running_settings"]["prefix_caching"]}
S, mean = ("default", "wm0.02", "wm0.05"), lambda x: sum(x) / len(x)
print("| Workload | Setting | Tokens/s | Change in each run | Mean | 95% interval | Stops | Mean first token, s |\n|---|---|---|---|---|---|---|---|")
G = {}
for w in ("chat", "long"):
    lost = [(s, d) for s in S for d in range(3) if (w, s, d) not in on]
    if lost:
        print(f"{w}: NOT JUDGED, missing {lost}")
        continue
    for s in S:
        r = [on[w, s, d] for d in range(3)]
        g = [100 * (x["tok_per_s"] / on[w, "default", d]["tok_per_s"] - 1) for d, x in enumerate(r)]
        G[w, s] = g
        h = 4.303 * (sum((x - mean(g)) ** 2 for x in g) / 2) ** .5 / 3 ** .5
        iv = "" if s == "default" else f"{mean(g) - h:+.1f} to {mean(g) + h:+.1f}%"
        print(f"| {w} | {s} | {mean([x['tok_per_s'] for x in r]):.0f} | {', '.join(f'{x:+.1f}' for x in g)} | {mean(g):+.1f}% | {iv} | {mean([x['preemptions'] for x in r]):.0f} | {mean([x['ttft_mean'] for x in r]):.1f} |")
say = lambda n, t, held, v: print(f"- {n} {t}: {'HELD' if held else 'MISSED'} ({v})")
f = lambda g: ", ".join(f"{x:+.1f}" for x in g)
print()
if ("chat", "wm0.05") in G:
    g = G["chat", "wm0.05"]
    say("C1", "chat: watermark 5% ahead in all three runs", min(g) > 0, f(g))
    say("C2", "chat: its mean gain is 1 to 8%", 1 <= mean(g) <= 8, f"{mean(g):+.1f}")
    if all(("chat", "default", d) in off for d in range(3)):
        c = [100 * (on["chat", "default", d]["tok_per_s"] / off["chat", "default", d]["tok_per_s"] - 1) for d in range(3)]
        say("C4", "chat: the default serves more with caching on, all three runs", min(c) > 0, f(c))
    if min(g) <= 0 and mean(g) < 1:
        print("CONSEQUENCE: recommend a watermark only with caching off; drop the proposal for vLLM's default")
    if mean(g) > 8:
        print("CONSEQUENCE: measured figures replace the modelled ones in the key points")
    if min(g) <= 0 and 1 <= mean(g) <= 8:
        print("CONSEQUENCE: not settled; print all three runs, advise to time it, do not post the proposal")
    if min(g) > 0 and mean(g) < 1:
        print("CONSEQUENCE: too small to matter in this case; do not post the proposal")
if ("long", "wm0.05") in G:
    say("C3", "long: the mean gain of 5% is 1 to 6%", 1 <= mean(G["long", "wm0.05"]) <= 6, f"{mean(G['long', 'wm0.05']):+.1f}")
if len(G) == 6:
    x = [abs(mean(G[w, "wm0.02"]) - mean(G[w, "wm0.05"])) for w in ("chat", "long")]
    say("C5", "the watermarks are within 2 points on both", max(x) <= 2, f(x))
# added Dec 29, before the runs
if ("chat", "wm0.05") in G:
    say("C6", "chat: the mean gain of 5% is 0 to 6%", 0 <= mean(G["chat", "wm0.05"]) <= 6, f"{mean(G['chat', 'wm0.05']):+.1f}")
    say("C7", "chat: the mean gain of 2% is 1 to 7%", 1 <= mean(G["chat", "wm0.02"]) <= 7, f"{mean(G['chat', 'wm0.02']):+.1f}")
    x = [100 * (on["chat", "default", d]["tok_per_s"] / m - 1) for d, m in enumerate((396, 366, 355.5))]     # middle of the three forms
    say("C9", "chat: the default is within 8% of the modelled speed in every run", max(map(abs, x)) <= 8, f(x))
if ("long", "wm0.05") in G:
    say("C8", "long: the mean gain of 5% is 2.5 to 8%", 2.5 <= mean(G["long", "wm0.05"]) <= 8, f"{mean(G['long', 'wm0.05']):+.1f}")
