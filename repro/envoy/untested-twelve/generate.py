"""Envoy's defaults (gw) and both limits 51 (gwFM) on the 12 of 19 Alibaba services on which the paper did not try them.
Run here with trace.json being envoy-check/envoy-remedy/trace_ordered.json. Writes calculated.txt, arms-tw<n>.json, envoy-tw<n>.json."""
import bisect, copy, json, random, statistics as st, sys
sys.path.insert(0, "..")
import formula as fo, probe_cost as pc
T = json.load(open("trace.json")); fo.LAM = .56
done = ("snPEbQbBcv", "VMyh749EU9", "qZBCJ-X_MI", "z83FDS020F", "XkZlXZsTX8", "KLH0K5XWXZ", "KraG_YzyRm")
new = [k for k in T if k.split("/")[1] not in done]; assert len(T) == 19 and len(new) == 12
out = open("calculated.txt", "w"); print("service, refused by the probe alone (%, calculated), median baseline x 1.25 / true median", file=out)
for i, k in enumerate(T):
    v = T[k]; m = sum(v) / len(v); s = sorted(x / m * 80 for x in v); random.seed(7)
    R = [pc.window([x / 1000 for x in s], .7, 3, 50) for _ in range(400)]; w = st.mean(x[0] for x in R); b = st.mean(x[1] for x in R)
    print(f"{('T%02d' % new.index(k)) if k in new else 'paper':6s} {k:24s} {100*b/(560*(63+w)):6.2f} {1.25*fo.predict(s, 50, .5)[0]/s[len(s)//2]:6.2f}", file=out)
base = json.load(open("../configs/envoy-gw0.json")); S = base["static_resources"]; assert S["listeners"][0]["name"] == "snP_gw"
arms = [(f"T{i:02d}_{q}", k, q) for q in ("gw", "gwFM") for i, k in enumerate(new)]
for g in range(6):
    c = copy.deepcopy(base); L = []; C = []; A = []
    for i, (name, trace, q) in enumerate(arms[g::6]):
        r = lambda o, p: json.loads(json.dumps(o).replace("snP_gw", name).replace(f'"port_value": {p}', f'"port_value": {p+i}'))
        l, k = r(S["listeners"][0], 10000), r(S["clusters"][0], 11000)
        gc = l["filter_chains"][0]["filters"][0]["typed_config"]["http_filters"][0]["typed_config"]["gradient_controller_config"]
        assert gc["sample_aggregate_percentile"]["value"] == 50 and gc["min_rtt_calc_params"]["request_count"] == 50 and gc["min_rtt_calc_params"]["min_concurrency"] == 3 and "min_concurrency_limit" not in gc["concurrency_limit_params"]
        if q == "gwFM": gc["min_rtt_calc_params"]["min_concurrency"] = gc["concurrency_limit_params"]["min_concurrency_limit"] = 51
        L.append(l); C.append(k); A.append(dict(Name=name, Port=10000 + i, Phases=[[930, .7]], Trace=trace, Ordered=True))
    c["static_resources"] = {**S, "listeners": L, "clusters": C}
    json.dump(c, open(f"envoy-tw{g}.json", "w")); json.dump(A, open(f"arms-tw{g}.json", "w"))
