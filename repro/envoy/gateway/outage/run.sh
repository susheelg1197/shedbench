set -e
kubectl apply -f "$1/objects.yaml"
kubectl wait --timeout=5m -n default deploy/fortio deploy/second --for=condition=Available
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
U="http://$SVC.envoy-gateway-system"
load(){ echo "== $1"; kubectl exec deploy/fortio -- fortio load -allow-initial-errors -uniform -nocatchup -c 30 -qps 100 -t 10s "$U/fast?delay=100ms" 2>&1 | grep "^Code\|^All done" || true; curl -s localhost:19000/stats | grep "http-10080.*rq_blocked\|listener_manager.listener_\(modified\|in_place_updated\)" ; date +%T; }
code(){ echo "-- /slow answers: $(kubectl exec deploy/fortio -- fortio curl -quiet "$U/slow" 2>&1 | grep -o "HTTP/1.1 [0-9]*" | head -1)"; }
load "1 first"; load "2 again"; code
kubectl scale deploy/second --replicas=0; kubectl wait --for=delete pod -l app=second --timeout=90s; sleep 5; code; load "3 other route has no pods"
kubectl scale deploy/second --replicas=1; kubectl wait deploy/second --for=condition=Available --timeout=90s; sleep 5; code; load "4 its pods are back"; load "5 again"
echo "== 6 an idle client connection while a route is added"
kubectl port-forward -n envoy-gateway-system "$POD" 18080:10080 >/dev/null & sleep 3
python3 "$1/hold.py" & H=$!; while [ ! -e /tmp/held ]; do sleep 0.2; done
kubectl get httproute slow -o json | jq '{apiVersion,kind,metadata:{name:"extra",namespace:"default"},spec:(.spec|.rules[0].matches[0].path.value="/extra")}' | kubectl apply -f -
sleep 4; curl -s localhost:19000/stats | grep "total_listeners_draining\|listener_manager.listener_modified"; wait $H
echo "== 7 the same without a change"; rm /tmp/held; python3 "$1/hold.py"
