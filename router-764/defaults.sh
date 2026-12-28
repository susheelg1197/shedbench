#!/bin/bash
# Launcher defaults in real time, 60 s streams, 16 slots, three builds: main (1240305), f3f4513, and the PR head (1d5b186).
# At most 30 runs at once. usage: defaults.sh <bin dir>   (about 45 minutes)
cd "$(dirname "$0")"; mkdir -p defaults; P=${PORT_BASE:-28000}; BINS=$1; ALL="main_1240305 f3f4513 head_1d5b186"
D="--scale 10 --slots 16 --fixed-len --keep --fail-thr 10 --thr 3 --open-s 60 --ret-after-open 10 --patience 1000"
run() { n=$1; b=$2; shift 2; for s in 0 1 2; do P=$((P+10)); python3.13 run_one.py --bin $BINS/$b --port $P --seed $s $D "$@" > defaults/$n-$b-$s.json 2> defaults/$n-$b-$s.err & W="$W $!"; done; }
STICKY="--load .6 --policy sticky_least_loaded --sessions 120 --route /v1/responses"
# requests bound to the probing worker, no retry on this route; f3f4513 runs past the 1800 s request timeout
run bound_stall f3f4513 --mode stall1 --end 225 $STICKY
W=
for b in $ALL; do
  run healthy_0.85 $b --mode healthy --load .85 --end 100 --policy cache_aware
  run stall_0.85 $b --mode stall1 --load .85 --end 100 --policy cache_aware
  run broken_0.85 $b --mode break --heal 40 --load .85 --end 100 --policy cache_aware   # 200, 4 tokens, then cut, until t = 400 s
done
wait $W
for b in $ALL; do run bound_healthy $b --mode healthy --end 100 $STICKY; done
for b in main_1240305 head_1d5b186; do run bound_stall $b --mode stall1 --end 100 $STICKY; done
wait; find defaults -name '*.err' -empty -delete
