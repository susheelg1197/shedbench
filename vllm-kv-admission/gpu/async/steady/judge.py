"""Judges D1-D6 of PLAN.md. usage: python judge.py results_async.jsonl"""
import json, sys
ok = lambda r: r["lengths_ok"] and r["ledger_ok"] and r["preemptions_run"] == r["preemptions_vllm_metric"] and "T4" in r["env"]["gpu"]
C = {}
for r in (json.loads(x) for x in open(sys.argv[1]) if x.strip()):
    s = r["env"]["running_settings"]
    if r["phase"] == "async" and r["load"] == "above" and ok(r):
        assert s["prefix_caching"] and s["async_scheduling"] and s["scheduler"] == "AsyncScheduler" and s["watermark"] == (0.02 if r["setting"] == "wm0.02" else 0), "wrong settings"
        assert (s["block_size"], s["blocks"], s["max_num_batched_tokens"]) == (64, 512, 2048), "not the changed plan of December 29"
        k = r["work"], r["setting"], r["seed"]; assert k not in C, ("two rows", k); C[k] = r
mean = lambda x: sum(x) / len(x); G, F, P = {}, {}, []
print("| Workload | Default, tokens/s | 2%, tokens/s | Change in each pair | Mean | 95% interval | Stops | Mean first token, s |\n|---|---|---|---|---|---|---|---|")
for w in ("chat", "long"):
    lost = [(s, d) for s in ("default", "wm0.02") for d in range(3) if (w, s, d) not in C]
    if lost: print(f"{w}: NOT JUDGED, missing {lost}"); continue
    a, b = ([C[w, s, d] for d in range(3)] for s in ("default", "wm0.02")); g = G[w] = [100 * (y["tok_per_s"] / x["tok_per_s"] - 1) for x, y in zip(a, b)]
    h = 4.303 * (sum((x - mean(g)) ** 2 for x in g) / 2) ** .5 / 3 ** .5; m = lambda r, f: mean([x[f] for x in r]); F[w] = 100 * (m(b, "ttft_mean") / m(a, "ttft_mean") - 1)
    P += [y["preemptions_run"] < x["preemptions_run"] for x, y in zip(a, b)]
    print(f"| {w} | {m(a, 'tok_per_s'):.0f} | {m(b, 'tok_per_s'):.0f} | {', '.join(f'{x:+.1f}' for x in g)} | {mean(g):+.1f}% | {mean(g) - h:+.1f} to {mean(g) + h:+.1f}% | {m(a, 'preemptions_run'):.0f} / {m(b, 'preemptions_run'):.0f} | {m(a, 'ttft_mean'):.1f} / {m(b, 'ttft_mean'):.1f} |")
say = lambda n, held, v: print(f"- {n}: {'HELD' if held else 'MISSED'} ({v})"); f = lambda x: ", ".join(f"{v:+.1f}" for v in x)
if "chat" in G: say("D1", mean(G["chat"]) > 0, f(G["chat"]))
if "long" in G: say("D2", mean(G["long"]) > 0, f(G["long"]))
if len(G) == 2:
    x = G["chat"] + G["long"]; say("D3", sum(v > 0 for v in x) >= 5, f"{sum(v > 0 for v in x)} of 6"); say("D4", all(0 <= mean(g) <= 9 for g in G.values()), f([mean(g) for g in G.values()]))
    say("D5", all(P), f"{sum(P)} of 6"); say("D6", max(F.values()) <= 10, f(F.values()))
    n = sum(mean(g) <= 0 for g in G.values())
    if n: print("CONSEQUENCE:", "do not post the proposal" if n == 2 else "the proposal's first paragraph names the workload that did not gain")
