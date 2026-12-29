"""The 90th percentile against the median, eight functions, independent draws, 70% then 150% load. Run here with ../trace_azure.json."""
import copy, json
base = json.load(open("../../first-run/envoy.json")); S = base["static_resources"]; T = list(json.load(open("../trace_azure.json"))); assert len(T) == 8
arms = [(f"F{i+1}_{q}", k, q) for q in ("rec", "med", "medlow") for i, k in enumerate(T)]
for g in range(6):
    c = copy.deepcopy(base); L = []; C = []; out = []
    for i, (name, trace, q) in enumerate((arms[g::6])):
        old = S["listeners"][0]["name"]
        l = json.loads(json.dumps(S["listeners"][0]).replace(old, name).replace('"port_value": 10000', f'"port_value": {10000+i}'))
        k = json.loads(json.dumps(S["clusters"][0]).replace(old, name).replace('"port_value": 11000', f'"port_value": {11000+i}'))
        gc = l["filter_chains"][0]["filters"][0]["typed_config"]["http_filters"][0]["typed_config"]["gradient_controller_config"]; m = gc["min_rtt_calc_params"]
        assert m["request_count"] == 50 and m["min_concurrency"] == 50 and gc["concurrency_limit_params"]["min_concurrency_limit"] == 25 and gc["sample_aggregate_percentile"]["value"] == 90
        m["request_count"] = 500
        if q != "medlow": m["min_concurrency"] = 51; gc["concurrency_limit_params"]["min_concurrency_limit"] = 51
        if q != "rec": gc["sample_aggregate_percentile"] = {"value": 50}
        L.append(l); C.append(k); out.append(dict(Name=name, Port=10000 + i, Phases=[[180, .7], [600, .7], [300, 1.5]], Trace=trace, Ordered=False))
    c["static_resources"] = {**S, "listeners": L, "clusters": C}
    json.dump(c, open(f"envoy-med{g}.json", "w")); json.dump(out, open(f"arms-med{g}.json", "w"))
