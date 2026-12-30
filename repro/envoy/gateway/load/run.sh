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
echo "== FILTERS"; jq -c '[..|objects|select(.gradient_controller_config?)|.gradient_controller_config]|unique[]' /tmp/dump.json
for n in plain default tuned capped; do
  echo "== LOAD $n"
  kubectl exec deploy/fortio -- fortio load -allow-initial-errors -c 40 -qps 150 -uniform -nocatchup -t 30s "http://$SVC.envoy-gateway-system/$n?delay=100ms" 2>&1 | grep "^Code\|^All done"
done
echo "== STATS"; curl -s localhost:19000/stats | grep "adaptive_concurrency"
