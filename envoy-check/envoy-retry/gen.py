import json
def hcm(name,port,filters,route):
    return {"name":name,"address":{"socket_address":{"address":"127.0.0.1","port_value":port}},"filter_chains":[{"filters":[{"name":"envoy.filters.network.http_connection_manager","typed_config":{"@type":"type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager","stat_prefix":name,"http_filters":filters+[{"name":"envoy.filters.http.router","typed_config":{"@type":"type.googleapis.com/envoy.extensions.filters.http.router.v3.Router"}}],"route_config":{"virtual_hosts":[{"name":"v","domains":["*"],"routes":[dict({"match":{"prefix":"/"}},**route)]}]}}}]}]}
ac={"name":"envoy.filters.http.adaptive_concurrency","typed_config":{"@type":"type.googleapis.com/envoy.extensions.filters.http.adaptive_concurrency.v3.AdaptiveConcurrency","gradient_controller_config":{"sample_aggregate_percentile":{"value":50},"concurrency_limit_params":{"concurrency_update_interval":"0.1s"},"min_rtt_calc_params":{"interval":"60s","request_count":50,"min_concurrency":3}},"enabled":{"default_value":True,"runtime_key":"x"}}}
delay={"name":"envoy.filters.http.fault","typed_config":{"@type":"type.googleapis.com/envoy.extensions.filters.http.fault.v3.HTTPFault","delay":{"fixed_delay":"1s","percentage":{"numerator":100}}}}
retry={"retry_on":"5xx,retriable-status-codes","retriable_status_codes":[503],"num_retries":3}
cl=lambda n,ps:{"name":n,"type":"STATIC","load_assignment":{"cluster_name":n,"endpoints":[{"lb_endpoints":[{"endpoint":{"address":{"socket_address":{"address":"127.0.0.1","port_value":p}}}} for p in ps]}]}}
json.dump({"admin":{"address":{"socket_address":{"address":"127.0.0.1","port_value":9901}}},"static_resources":{"listeners":[
 hcm("limited",10000,[ac],{"route":{"cluster":"slow","retry_policy":retry}}),
 hcm("control",10001,[],{"route":{"cluster":"bad","retry_policy":retry}}),
 hcm("s1",11000,[delay],{"direct_response":{"status":200}}),hcm("s2",11001,[delay],{"direct_response":{"status":200}}),
 hcm("b1",11002,[],{"direct_response":{"status":503}})],
 "clusters":[cl("slow",[11000,11001]),cl("bad",[11002])]}},open("envoy.json","w"),indent=1)
