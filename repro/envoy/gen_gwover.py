# Proposed defaults under overload and recovery: 70% for 330 s, 150% for 210 s, 70% for 360 s. Trace in original order, 64 workers. Slots rotated per service.
import json
src=open('gen_gw.py').read().split("for i in range(6)")[0]; exec(src)
kinds={'off':{},**kinds}
for i,x in enumerate(('snPEbQbBcv','KraG_YzyRm','VMyh749EU9')):
    k=pick(x); a=[(k.split('/')[1][:3]+'_'+q,k,o) for q,o in kinds.items()]; a=a[i:]+a[:i]; g=f'gwover{i}'; mk(g,a,1)
    A=json.load(open(f'arms-{g}.json'))
    for y in A: y['Phases']=[[330,.7],[210,1.5],[360,.7]]
    json.dump(A,open(f'arms-{g}.json','w'))
    E=json.load(open(f'envoy-{g}.json'))
    for l in E['static_resources']['listeners']:
        if l['name'].endswith('_off'): l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'].pop(0)
    json.dump(E,open(f'envoy-{g}.json','w'))
