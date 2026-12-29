"""The paper's settings (rec: 500 samples, both limits 51, 90th percentile) and the same with the median (med), on the twelve services, 70% then 150% load.
Run here with trace.json being envoy-check/envoy-remedy/trace_ordered.json."""
import copy, json, sys
sys.path.insert(0, "../..")
import formula as fo
fo.LAM = .56; T = json.load(open("trace.json")); base = json.load(open("../../first-run/envoy.json")); S = base["static_resources"]
done = ("snPEbQbBcv", "VMyh749EU9", "qZBCJ-X_MI", "z83FDS020F", "XkZlXZsTX8", "KLH0K5XWXZ", "KraG_YzyRm")
new = [k for k in T if k.split("/")[1] not in done]; assert len(new) == 12
out = open("calculated.txt", "w"); print("service, baseline x 1.25 / true value with 500 samples: 90th percentile, median; then 45th, 55th and 60th percentile / median", file=out)
for i, k in enumerate(new):
    v = T[k]; m = sum(v) / len(v); s = sorted(x / m * 80 for x in v); q = lambda p: s[int(p * len(s))]
    print(f"T{i:02d} {k:24s}" + "".join(f"{1.25*fo.predict(s, 500, p)[0]/q(p):7.2f}" for p in (.9, .5)) + "  " + "".join(f"{q(p)/q(.5):7.2f}" for p in (.45, .55, .6)), file=out)
arms = [(f"T{i:02d}_{q}", k, q) for q in ("rec", "med") for i, k in enumerate(new)]
for g in range(6):
    c = copy.deepcopy(base); L = []; C = []; A = []
    for i, (name, trace, q) in enumerate(arms[g::6]):
        old = S["listeners"][0]["name"]
        l = json.loads(json.dumps(S["listeners"][0]).replace(old, name).replace('"port_value": 10000', f'"port_value": {10000+i}'))
        k = json.loads(json.dumps(S["clusters"][0]).replace(old, name).replace('"port_value": 11000', f'"port_value": {11000+i}'))
        gc = l["filter_chains"][0]["filters"][0]["typed_config"]["http_filters"][0]["typed_config"]["gradient_controller_config"]; m = gc["min_rtt_calc_params"]
        assert m["request_count"] == 50 and m["min_concurrency"] == 50 and gc["concurrency_limit_params"]["min_concurrency_limit"] == 25 and gc["sample_aggregate_percentile"]["value"] == 90
        m["request_count"] = 500; m["min_concurrency"] = 51; gc["concurrency_limit_params"]["min_concurrency_limit"] = 51
        if q == "med": gc["sample_aggregate_percentile"] = {"value": 50}
        L.append(l); C.append(k); A.append(dict(Name=name, Port=10000 + i, Phases=[[180, .7], [600, .7], [300, 1.5]], Trace=trace, Ordered=True))
    c["static_resources"] = {**S, "listeners": L, "clusters": C}
    json.dump(c, open(f"envoy-rt{g}.json", "w")); json.dump(A, open(f"arms-rt{g}.json", "w"))
