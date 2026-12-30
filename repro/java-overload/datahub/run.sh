#!/bin/sh
# Fetches Netflix/concurrency-limits v0.5.3, compiles its core classes with two small logger stubs, and runs the three programs.
# Needs git and a JDK 17 or newer. DataHubTrace also needs the trace extracts: ../../papertrace (fetch.sh) and ../../papertrace/azure.
#   ./run.sh DataHub | ./run.sh Slow | ./run.sh DataHubTrace ALIBABA.csv AZURE.csv
set -e
cd "$(dirname "$0")"
[ -n "$JAVA_HOME" ] && PATH="$JAVA_HOME/bin:$PATH"
P=${1:?DataHub, Slow or DataHubTrace}; shift
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
git init -q "$W/src"
git -C "$W/src" fetch -q --depth 1 https://github.com/Netflix/concurrency-limits 414f64ddd2ad758145f3a8cdbcf1c95a89921062
git -C "$W/src" checkout -q FETCH_HEAD
javac -nowarn -d "$W/out" -sourcepath "../stubs:$W/src/concurrency-limits-core/src/main/java" "$P.java"
java -cp "$W/out" "$P" "$@"
