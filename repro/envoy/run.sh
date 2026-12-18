#!/bin/bash
# ./run.sh group...
cd "$(dirname "$0")"
for g in "$@"; do cp arms-$g.json arms.json
docker run --rm -v "$PWD:/w" --entrypoint /bin/bash envoyproxy/envoy:v1.40.2 -c "
ulimit -n 100000
/w/harness serve & envoy -c /w/envoy-$g.json --concurrency 2 -l error &
sleep 5; /w/harness scrape > /w/scrape-$g.raw 2>/dev/null &
sleep 5; /w/harness load" > results-$g.txt 2>&1; done
