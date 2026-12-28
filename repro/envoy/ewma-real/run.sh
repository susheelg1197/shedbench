#!/bin/bash
# ./run.sh group...   Needs Docker, ./harness (CGO_ENABLED=0 GOOS=linux go build -o harness main.go) and ../trace_ordered.json copied here.
cd "$(dirname "$0")"
I=${IMAGE:-envoyproxy/envoy:dev-8e992fc377eeabe40b5e70ae770b85c925113321}
for g in "$@"; do cp arms-$g.json arms.json
docker run --rm -v "$PWD:/w" --entrypoint /bin/bash "$I" -c "
ulimit -n 100000
envoy --version; envoy --mode validate -c /w/envoy-$g.json || exit 1
/w/harness serve & envoy -c /w/envoy-$g.json --concurrency 2 -l error &
sleep 5; /w/harness scrape > /w/scrape-$g.raw 2>/dev/null &
sleep 5; /w/harness load" > results-$g.txt 2>&1; done
