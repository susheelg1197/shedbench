#!/bin/bash
# Bursts and steady load 1.4 with blocks of 64 instead of 16 tokens, same cache in tokens, recorded T4 step times (BLOCK-SIZE.md).
# usage (in vllm-kv-admission): bash gpu/prefix-caching/block_size.sh PYTHON VLLM_SRC WORKDIR
set -e
K=$PWD; W=$3; mkdir -p "$W"
for n in 16 64; do
  D="$W/$n"; rm -rf "$D"; cp -R "$K" "$D"; cd "$D"
  sed -i.bak "s/^BLOCK = 16$/BLOCK = $n/" admission.py; grep -q "^BLOCK = $n$" admission.py
  sed -i.bak "s/blocks=2048, max_len/blocks=$((32768 / n)), max_len/" gpu/prefix-caching/stairs_gpu.py; grep -q "blocks=$((32768 / n)), " gpu/prefix-caching/stairs_gpu.py
  sed -i.bak "s/A.build(setting, 2048,/A.build(setting, $((32768 / n)),/" gpu/prefix-caching/stairs_steady.py; grep -q "A.build(setting, $((32768 / n))," gpu/prefix-caching/stairs_steady.py
  "$1" gpu/prefix-caching/stairs_gpu.py "$2" gpu/prefix-caching/stairs_fit.json "$W/burst-$n.json" >/dev/null 2>"$W/err"
  for c in 0 1; do for w in chat:steady long:long; do
    J=(); for s in default wm0.02 wm0.05; do for d in 0 1 2; do J+=("${w%%:*}:above:$s:$d"); done; done
    CACHING=$c STEADY="$K/gpu/steady" STAIRS="$K/gpu/prefix-caching/stairs_fit.json" FITKEY=${w##*:} "$1" gpu/prefix-caching/stairs_steady.py "$2" "$D" "$W/steady-$n-$c.json" "${J[@]}" >/dev/null 2>"$W/err"
  done; done
done
"$1" - "$W" <<'P'
import json, sys
W = sys.argv[1]; G = {}
for n in (16, 64):
    T = {(bool(r[0]), r[1] + ", burst", r[2], r[3]): 1 / r[7] for r in json.load(open(f"{W}/burst-{n}.json"))}
    for c in (0, 1): T |= {(bool(c), r["work"] + ", steady 1.4", r["setting"], r["seed"]): r["tok_per_s"] for r in json.load(open(f"{W}/steady-{n}-{c}.json"))}
    for (c, w, s, d), v in T.items():
        if s in ("wm0.02", "wm0.05"): G.setdefault((w, s, c), {}).setdefault(n, []).append(100 * (v / T[c, w, "default", d] - 1))
print("| Workload | Setting | Caching | 16 | 64 |\n|---|---|---|---|---|")
for (w, s, c), g in sorted(G.items()): print(f"| {w} | {s} | {'on' if c else 'off'} | " + " | ".join(f"{sum(g[n]) / 3:+.1f}%" for n in (16, 64)) + " |")
P
