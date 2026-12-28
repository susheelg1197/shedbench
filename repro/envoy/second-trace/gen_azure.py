"""Four settings and 'off' for the eight functions of selection.txt. Run in this folder with trace_azure.json; writes arms-az<n>.json, envoy-az<n>.json.
With the argument "independent": the same with independent draws instead of the recorded order, written as azi<n>."""
import copy, json, sys
IND = sys.argv[1:] == ["independent"]; P = "azi" if IND else "az"
base = json.load(open("../first-run/envoy.json")); S = base["static_resources"]; T = list(json.load(open("trace_azure.json"))); assert len(T) == 8
arms = [(f"F{i+1}_{q}", k, q) for q in ("docs", "n500", "rec", "def", "off") for i, k in enumerate(T)]
for g in range(10):
    c = copy.deepcopy(base); L = []; C = []; out = []
    for i, (name, trace, q) in enumerate(arms[g::10]):
        old = S["listeners"][0]["name"]
        l = json.loads(json.dumps(S["listeners"][0]).replace(old, name).replace('"port_value": 10000', f'"port_value": {10000+i}'))
        k = json.loads(json.dumps(S["clusters"][0]).replace(old, name).replace('"port_value": 11000', f'"port_value": {11000+i}'))
        f = l["filter_chains"][0]["filters"][0]["typed_config"]["http_filters"][0]["typed_config"]; gc = f["gradient_controller_config"]; m = gc["min_rtt_calc_params"]
        assert m["request_count"] == 50 and m["min_concurrency"] == 50 and gc["concurrency_limit_params"]["min_concurrency_limit"] == 25
        if q in ("n500", "rec"): m["request_count"] = 500
        if q == "rec": m["min_concurrency"] = 51; gc["concurrency_limit_params"]["min_concurrency_limit"] = 51
        if q == "def":
            gc["sample_aggregate_percentile"] = {"value": 50}; gc["concurrency_limit_params"] = {"concurrency_update_interval": "0.1s"}
            gc["min_rtt_calc_params"] = {"jitter": {"value": 10}, "interval": "60s", "request_count": 50, "min_concurrency": 3}
        if q == "off": f["enabled"] = {"default_value": False, "runtime_key": "off." + name}
        L.append(l); C.append(k); out.append(dict(Name=name, Port=10000 + i, Phases=[[930, .7]], Trace=trace, Ordered=not IND))
    c["static_resources"] = {**S, "listeners": L, "clusters": C}
    json.dump(c, open(f"envoy-{P}{g}.json", "w")); json.dump(out, open(f"arms-{P}{g}.json", "w"))
