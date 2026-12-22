#!/bin/bash
# Usage: ./run.sh [seconds]   Needs Docker and ./harness (CGO_ENABLED=0 GOOS=linux go build -o harness .)
cd "$(dirname "$0")"
docker run --rm -v "$PWD:/w" --entrypoint /bin/bash envoyproxy/envoy:v1.40.2 -c "
ulimit -n 100000
envoy --version
/w/harness serve & envoy -c /w/envoy.json --concurrency 2 -l error &
sleep 5; /w/harness load ${1:-930}"
