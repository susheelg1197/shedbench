#!/bin/sh
# Rebuilds ./gcl: go-concurrency-limits v1.0.2 with pull request 274 applied.
set -e
cd "$(dirname "$0")"
(cd ../.. && go mod download github.com/platinummonkey/go-concurrency-limits)
D=$(cd ../.. && go list -m -f '{{.Dir}}' github.com/platinummonkey/go-concurrency-limits)
rm -rf gcl && cp -R "$D" gcl && chmod -R u+w gcl
(cd gcl && patch -p1 < ../../../upstream/default-limiter-average-rtt.patch)
