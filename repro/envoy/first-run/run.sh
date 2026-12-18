#!/bin/bash
# Envoy 1.40.2, documentation example settings, 19 public-trace interfaces plus one steady control. $1 = seconds per group
cd "$(dirname "$0")"; : > results.txt
for g in 0 1 2 3; do cp arms-$g.json arms.json
docker run --rm -v "$PWD:/w" --entrypoint /bin/bash envoyproxy/envoy:v1.40.2 -c "
ulimit -n 100000
/w/harness serve & envoy -c /w/envoy.json --concurrency 2 -l error &
sleep 5; bash /w/scrape.sh > /w/minrtt-$g.raw 2>/dev/null &
sleep 5; /w/harness load $1" >> results.txt 2>&1; done
