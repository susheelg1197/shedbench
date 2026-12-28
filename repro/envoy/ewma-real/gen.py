"""Writes arms-<group>.json and envoy-<group>.json for the real-Envoy runs of the probe-free controller. Filter settings: README.md"""
import copy, json, re
base = json.load(open('../first-run/envoy.json')); S = base['static_resources']
FULL = {'snP': 'MS_51052/snPEbQbBcv', 'KLH': 'MS_15600/KLH0K5XWXZ', 'Kra': 'MS_15600/KraG_YzyRm', 'XkZ': 'MS_48385/XkZlXZsTX8', 'z83': 'MS_37235/z83FDS020F', 'FME': 'MS_15934/FME9Tstnuy', 'O5m': 'MS_37235/O5munyZNVT', 'z23': 'MS_15934/z23nSeWGhG'}
def mk(g, arms):
    c = copy.deepcopy(base); L = []; C = []; out = []
    for i, (name, kind, shape) in enumerate(arms):
        old = S['listeners'][0]['name']
        l = json.loads(json.dumps(S['listeners'][0]).replace(old, name).replace('"port_value": 10000', f'"port_value": {10000+i}'))
        k = json.loads(json.dumps(S['clusters'][0]).replace(old, name).replace('"port_value": 11000', f'"port_value": {11000+i}'))
        f = l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']; gc = f['gradient_controller_config']
        if kind == 'ewma': del f['gradient_controller_config']; f['ewma_controller_config'] = {}
        elif kind == 'ewma64': del f['gradient_controller_config']; f['ewma_controller_config'] = {'initial_concurrency': 64}
        elif kind == 'gradient': # the settings the paper recommends
            gc['concurrency_limit_params']['min_concurrency_limit'] = 51; gc['min_rtt_calc_params'].update(min_concurrency=51, request_count=500)
        else: raise ValueError(kind)
        L.append(l); C.append(k); out.append(dict(Name=name, Port=10000+i, **shape))
    c['static_resources'] = {**S, 'listeners': L, 'clusters': C}
    json.dump(c, open(f'envoy-{g}.json', 'w'), indent=1); json.dump(out, open(f'arms-{g}.json', 'w'), indent=1)
H = [(f'h_{k}', 'ewma', dict(Trace=v, Ordered=True, Phases=[[180, .7], [750, .7]])) for k, v in FULL.items()]
mk('healthy0', H[::2]); mk('healthy1', H[1::2])
st = dict(Phases=[[600, .35], [300, .35], [900, .35]], Slow=[600, 2.5])
mk('step', [('s_ewma1', 'ewma', st), ('s_ewma2', 'ewma', st), ('s_ewmatrace', 'ewma', dict(st, Trace=FULL['snP'], Ordered=True)), ('s_gradient', 'gradient', st)])
ov = dict(Phases=[[300, .5], [6600, 2], [600, 2]])
mk('over', [('o_ewma1', 'ewma', ov), ('o_ewma2', 'ewma', ov), ('o_gradient', 'gradient', ov)])
sl = dict(Mean=1000, Phases=[[600, .7], [900, .7]])
mk('slow', [('l_ewma1', 'ewma', sl), ('l_ewma2', 'ewma', sl), ('l_ewmatrace', 'ewma', dict(sl, Trace=FULL['snP'], Ordered=True))])
b = dict(Phases=[[180, .7], [300, .7]])
mk('start', [('b_def', 'ewma', b), ('b_i64', 'ewma64', b), ('b_deftrace', 'ewma', dict(b, Trace=FULL['snP'], Ordered=True)), ('b_i64trace', 'ewma64', dict(b, Trace=FULL['snP'], Ordered=True))])
