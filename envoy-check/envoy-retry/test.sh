envoy -c /w/envoy.json --concurrency 1 -l error & sleep 3
req(){ exec 3<>/dev/tcp/127.0.0.1/$1; printf "GET $2 HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n" >&3; cat <&3; }
for i in $(seq 10); do (req 10000 / | head -1) & P="$P $!"; done; wait $P
echo "-- control, 10 requests to a backend that always answers 503"
for i in $(seq 10); do (req 10001 / | head -1); done | sort | uniq -c
req 9901 /stats | grep -E 'rq_blocked|cluster.(slow|bad).upstream_rq_(total|retry):'
