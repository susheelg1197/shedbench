set -e
kubectl apply -f "$1/objects.yaml"
kubectl wait --timeout=5m -n default deploy/fortio --for=condition=Available
kubectl wait --timeout=5m -n default gateway/eg --for=condition=Programmed
L=gateway.envoyproxy.io/owning-gateway-name=eg
kubectl wait --timeout=5m -n envoy-gateway-system pod -l $L --for=condition=Ready
SVC=$(kubectl get svc -n envoy-gateway-system -l $L -o jsonpath='{.items[0].metadata.name}')
POD=$(kubectl get pod -n envoy-gateway-system -l $L -o jsonpath='{.items[0].metadata.name}')
sleep 10
echo "== POLICIES"; kubectl get backendtrafficpolicy -o json | jq -r '.items[]|[.metadata.name,(.status.ancestors[]?.conditions[]?|.type+"="+.status)]|join(" ")'
kubectl port-forward -n envoy-gateway-system "$POD" 19000:19000 >/dev/null & sleep 4
curl -s localhost:19000/server_info | jq -r .version
curl -s localhost:19000/stats | grep "listener_manager.listener_\(added\|create_failure\)\|update_rejected" | tee /tmp/lds.txt
curl -s localhost:19000/config_dump > /tmp/dump.json
echo "== FILTERS"; jq -r '[..|objects|select(.name?)|.name|strings|select(startswith("envoy.filters.http.adaptive_concurrency"))]|unique[]' /tmp/dump.json
U="http://$SVC.envoy-gateway-system"
load(){ kubectl exec deploy/fortio -- fortio load -allow-initial-errors -uniform -nocatchup -timeout 100s "$@" 2>&1 | grep "^Code\|^All done" || true; }
kubectl exec deploy/fortio -- fortio curl -quiet "$U/moved" 2>&1 | head -1 || true
echo "== fast alone"; load -c 30 -qps 100 -t 30s "$U/fast?delay=100ms"
echo "== fast beside slow"; load -c 60 -qps 20 -t 40s "$U/slow?delay=2s" > /tmp/slow.txt & S=$!
sleep 5; load -c 30 -qps 100 -t 30s "$U/fast?delay=100ms"; wait $S; echo "-- slow itself"; cat /tmp/slow.txt
echo "== stream: 3 held"; load -c 3 -n 3 -qps 0 "$U/stream?delay=60s" > /tmp/held.txt & S=$!
sleep 5; load -c 4 -qps 10 -t 20s "$U/stream?delay=10ms"
echo "-- fast meanwhile"; load -c 30 -qps 100 -t 20s "$U/fast?delay=100ms"
wait $S; echo "-- held"; cat /tmp/held.txt
