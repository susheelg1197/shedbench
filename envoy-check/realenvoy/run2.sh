#!/bin/bash
# ./run2.sh baseline 330 ; ./run2.sh repeats 930
cd "$(dirname "$0")"; cp arms-$1.json arms.json
docker run --rm -v "$PWD:/w" --entrypoint /bin/bash envoyproxy/envoy:v1.40.2 -c "
ulimit -n 100000
/w/harness serve & envoy -c /w/envoy-$1.json --concurrency 2 -l error &
sleep 5; bash /w/scrape.sh > /w/minrtt-$1.raw 2>/dev/null &
sleep 5; /w/harness load $2" > results-$1.txt 2>&1
