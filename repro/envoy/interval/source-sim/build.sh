#!/bin/bash
# ./build.sh OUT_DIR: fetches Envoy's gradient_controller (v1.40.2) and libcircllhist, and compiles both variants in OUT_DIR
set -e; cd "$(dirname "$0")"; O=${1:?output folder}; mkdir -p "$O/src"
E=https://raw.githubusercontent.com/envoyproxy/envoy/v1.40.2/source/extensions/filters/http/adaptive_concurrency/controller
H=https://raw.githubusercontent.com/openhistogram/libcircllhist/9b0cb1658522557e98e5b15e33acb26eac5e814f/src
for f in gradient_controller.cc gradient_controller.h; do curl -sfL -o "$O/src/$f" $E/$f; done
for f in circllhist.c circllhist.h cdflib.h; do curl -sfL -o "$O/src/$f" $H/$f; done
echo 'void cumbin(void){__builtin_trap();} /* only used by hist_downsample, which is not called */' > "$O/src/stub.c"
cc -O1 -w -I"$O/src" -c "$O/src/circllhist.c" -o "$O/h.o"; cc -w -c "$O/src/stub.c" -o "$O/s.o"
for v in now capped; do mkdir -p "$O/$v"; cp "$O/src/"gradient_controller.* "$O/$v/"; if [ $v = capped ]; then python3 patch.py "$O/$v"; fi
(echo '#include "shim.h"'; cat "$O/$v/gradient_controller.h" "$O/$v/gradient_controller.cc" | grep -v '^#include\|^#pragma once') > "$O/$v/ctl.inc"
c++ -std=c++20 -O2 -w -I"$O/$v" -I"$O/src" -I. main.cpp "$O/h.o" "$O/s.o" -lm -o "$O/$v/run"; done
