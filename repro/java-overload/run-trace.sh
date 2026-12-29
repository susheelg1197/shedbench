#!/bin/sh
# Fetches Netflix/concurrency-limits at a fixed commit, compiles its core classes with two small logger stubs, and runs Trace.
# Needs git, a JDK 17 or newer, and the trace extract: run ../papertrace/fetch.sh first. About two minutes.
set -e
cd "$(dirname "$0")"
[ -n "$JAVA_HOME" ] && PATH="$JAVA_HOME/bin:$PATH"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
git init -q "$W/src"
git -C "$W/src" fetch -q --depth 1 https://github.com/Netflix/concurrency-limits 78a74b9878d38c4c048b0304ce12a162ab7b7222
git -C "$W/src" checkout -q FETCH_HEAD
javac -nowarn -d "$W/out" -sourcepath "stubs:$W/src/concurrency-limits-core/src/main/java" Trace.java
java -cp "$W/out" Trace ../papertrace/data/alibaba2022_rt.csv
