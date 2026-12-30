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
U="http://$SVC.envoy-gateway-system"
load(){ echo "== $1"; kubectl exec deploy/fortio -- fortio load -allow-initial-errors -uniform -nocatchup -c 30 -qps 100 -t 10s "$U/fast?delay=100ms" 2>&1 | grep "^Code\|^All done" || true; curl -s localhost:19000/stats | grep "http-10080.*rq_blocked\|listener_manager.listener_\(modified\|in_place_updated\)" ; date +%T; }
kubectl get httproute slow -o json | jq '{apiVersion,kind,metadata:{name:"extra",namespace:"default"},spec:(.spec|.rules[0].matches[0].path.value="/extra")}' > /tmp/extra.json
kubectl get httproute moved -o json | jq '{apiVersion,kind,metadata:{name:"moved2",namespace:"default"},spec:(.spec|.rules[0].matches[0].path.value="/moved2")}' > /tmp/moved2.json
load "1 first"; load "2 again"
kubectl apply -f /tmp/moved2.json; sleep 5; load "5 after adding a redirect route"
kubectl apply -f /tmp/extra.json; sleep 5; load "3 after adding a route"; load "4 again"
