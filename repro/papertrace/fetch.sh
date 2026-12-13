#!/bin/bash
# Builds interfaces.txt and data/alibaba2022_rt.csv from the public Alibaba 2022 microservice trace
# (https://github.com/alibaba/clusterdata/tree/master/cluster-trace-microservices-v2022).
# Two streaming passes over the first ten MSCallGraph files (30 minutes, about 2.2 GB each pass):
#   1. per-interface response-time histograms, from which select.py applies the selection rule;
#   2. the calls of the selected interfaces. The raw trace is never written to disk.
# The trace contains repeated records; a record identical in every field to an earlier one in the same
# file is dropped in both passes.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data
base=https://aliopentrace.oss-cn-beijing.aliyuncs.com/v2022MicroservicesTraces/CallGraph
for i in 0 1 2 3 4 5 6 7 8 9; do
  curl -sL "$base/CallGraph_$i.tar.gz" | tar -xzO 2>/dev/null |
    awk -F, '$5=="rpc" && $9!="UNKNOWN" && !seen[$0]++ {c[$9","$8","$11]++} END{for(k in c) print k","c[k]}' > data/agg_$i.csv
done
python3 select.py data/agg_?.csv > interfaces.txt 2> select.log
: > data/alibaba2022_rt.csv
for i in 0 1 2 3 4 5 6 7 8 9; do
  curl -sL "$base/CallGraph_$i.tar.gz" | tar -xzO 2>/dev/null |
    awk -F, 'NR==FNR{k[$1","$2]=1;next} $5=="rpc" && (($9","$8) in k) && !seen[$0]++ {print $1","$9","$8","$11}' interfaces.txt - \
    >> data/alibaba2022_rt.csv
done
wc -l interfaces.txt data/alibaba2022_rt.csv
