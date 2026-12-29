"""Filter off with Envoy's own request limits against the raised ones of the paper. Run in repro/envoy, with trace.json there."""
import json
exec(open('gen_gw.py').read().split("for i in range(6)")[0])
FULL = {'f': 51, 'm': 51, 'n': 500}
kinds = {'raised': {}, 'default': {}, 'rec': FULL, 'recdefault': FULL}
for i, x in enumerate(('snPEbQbBcv', 'KraG_YzyRm', 'VMyh749EU9')):
    k = pick(x); a = [(k.split('/')[1][:3] + '_' + q, k, o) for q, o in kinds.items()]; a = a[i:] + a[:i]; g = f'cap{i}'; mk(g, a, 1)
    A = json.load(open(f'arms-{g}.json'))
    for y in A: y['Phases'] = [[330, .7], [210, 1.5], [360, .7]]
    json.dump(A, open(f'arms-{g}.json', 'w'))
    E = json.load(open(f'envoy-{g}.json'))
    for l in E['static_resources']['listeners']:
        if l['name'].split('_')[-1] in ('raised', 'default'): l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'].pop(0)
    for c in E['static_resources']['clusters']:
        if c['name'].endswith('default'): del c['circuit_breakers']
    json.dump(E, open(f'envoy-{g}.json', 'w'))
