#!/bin/bash
# logs min_rtt_msecs from Envoy's admin endpoint every 0.2 s
while :; do exec 3<>/dev/tcp/127.0.0.1/9901 && printf 'GET /stats?filter=min_rtt_msecs HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' >&3 && grep min_rtt <&3 | tr -d '\r'; exec 3>&-; sleep 0.2; done
