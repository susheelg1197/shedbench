"""Writes arms-*.json and envoy-*.json. Run in repro/envoy with trace.json (= envoy-check/envoy-remedy/trace_ordered.json) there."""
import json
exec(open('gen_gw.py').read().split("for i in range(6)")[0])
REC = {'f': 51, 'm': 51, 'n': 500}; V, S0, T01, T10 = map(pick, ('VMyh749EU9', 'snPEbQbBcv', 'FME9Tstnuy', 'VqY4vkqzu-'))
def group(g, rows, phases):          # rows: name, trace ('' = every call takes 80 ms), recommended settings?, interval, slowdown
    mk(g, [(n, t or V, REC if rec else {}) for n, t, rec, _, _ in rows], 1)
    A = json.load(open(f'arms-{g}.json')); E = json.load(open(f'envoy-{g}.json'))
    for a, l, (n, t, rec, sec, x) in zip(A, E['static_resources']['listeners'], rows):
        a.update(Phases=phases, Trace=t, Ordered=bool(t))
        if x: a['Slow'] = [700, x]
        c = l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']
        c['min_rtt_calc_params']['interval'] = f'{sec}s'
        if rec: c['sample_aggregate_percentile'] = {'value': 90}
    json.dump(A, open(f'interval/arms-{g}.json', 'w')); json.dump(E, open(f'interval/envoy-{g}.json', 'w'))
STEP, HEALTHY = [[1600, .35]], [[330, .7], [2400, .7]]
group('step0', [('c15_60', '', 0, 60, 1.5), ('c15_300', '', 0, 300, 1.5), ('c18_60', '', 0, 60, 1.8), ('c18_300', '', 0, 300, 1.8)], STEP)
group('step1', [('c25_60', '', 0, 60, 2.5), ('c25_300', '', 0, 300, 2.5), ('t18_60', V, 0, 60, 1.8), ('t18_300', V, 0, 300, 1.8)], STEP)
group('step2', [('rc18_300', '', 1, 300, 1.8), ('rt18_300', V, 1, 300, 1.8), ('rc25_300', '', 1, 300, 2.5), ('t25_300', V, 0, 300, 2.5)], STEP)
group('healthy0', [('snP_60', S0, 0, 60, 0), ('snP_300', S0, 0, 300, 0), ('VMy_60', V, 0, 60, 0), ('VMy_300', V, 0, 300, 0)], HEALTHY)
group('healthy1', [('T01_60', T01, 0, 60, 0), ('T01_300', T01, 0, 300, 0), ('T10_60', T10, 0, 60, 0), ('T10_300', T10, 0, 300, 0)], HEALTHY)
group('healthy2', [('rT01_60', T01, 1, 60, 0), ('rT01_300', T01, 1, 300, 0), ('rVMy_60', V, 1, 60, 0), ('rVMy_300', V, 1, 300, 0)], HEALTHY)
