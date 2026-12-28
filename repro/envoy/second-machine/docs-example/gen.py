"""The example of Envoy's documentation with only request_count changed to 500 (pull request envoyproxy/envoy#50442), and as it is today.
Writes arms-<group>.json and envoy-<group>.json from ../../configs. usage: python3 gen.py"""
import copy, json
C = "../../configs/"; arms = []; lis = []; clu = []
for i in range(5):
    a = json.load(open(f"{C}arms-order{i}.json")); e = json.load(open(f"{C}envoy-order{i}.json"))["static_resources"]; base = json.load(open(f"{C}envoy-order{i}.json"))
    for x, l, k in zip(a, e["listeners"], e["clusters"]):
        assert x["Name"] == l["name"] == k["name"]
        if x["Name"].endswith("_docs"): arms.append((x, l, k))
assert len(arms) == 8
def make(g, items):
    c = copy.deepcopy(base); A = []; L = []; K = []
    for i, ((x, l, k), n) in enumerate(items):
        old = x["Name"]; new = old.replace("_docs", f"_n{n}")
        r = lambda o: json.loads(json.dumps(o).replace(old, new))
        x, l, k = r(x), r(l), r(k)
        x["Port"] = 10000 + i; l["address"]["socket_address"]["port_value"] = 10000 + i
        k["load_assignment"]["endpoints"][0]["lb_endpoints"][0]["endpoint"]["address"]["socket_address"]["port_value"] = 11000 + i
        p = l["filter_chains"][0]["filters"][0]["typed_config"]["http_filters"][0]["typed_config"]["gradient_controller_config"]
        assert p["min_rtt_calc_params"]["request_count"] == 50 and p["min_rtt_calc_params"]["min_concurrency"] == 50 and p["concurrency_limit_params"]["min_concurrency_limit"] == 25
        p["min_rtt_calc_params"]["request_count"] = n
        A.append(x); L.append(l); K.append(k)
    c["static_resources"]["listeners"] = L; c["static_resources"]["clusters"] = K
    json.dump(A, open(f"arms-{g}.json", "w"), indent=1); json.dump(c, open(f"envoy-{g}.json", "w"), indent=1)
mix = [(a, 500 if (i + j) % 2 else 50) for j in range(2) for i, a in enumerate(arms)]  # every group holds both settings
for g in range(4): make(f"docs{g}", mix[4 * g:4 * g + 4])
