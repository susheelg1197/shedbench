# Settings chosen for 64 workers on servers that really have 32 or 128. Loads are shares of the REAL capacity. 70% 330 s, 90% 330 s, 150% 210 s, 70% 240 s.
src=open('gen_fixed.py').read().split("for i,x in enumerate")[0]; exec(src)
K.pop('gw'); K['fix64']=K.pop('fix64')
for i,(x,w) in enumerate([(x,w) for w in(128,32) for x in('snPEbQbBcv','KraG_YzyRm','VMyh749EU9')]):
    k=pick(x); a=[(f"{k.split('/')[1][:3]}{w}_{q}",k,o) for q,o in K.items()]; a=a[i%4:]+a[:i%4]; g=f'wrong{i}'; mk(g,a,1); X={n:o.get('x') for n,_,o in a}
    A=json.load(open(f'arms-{g}.json'))
    for y in A: y['Phases']=P; y['Workers']=w
    json.dump(A,open(f'arms-{g}.json','w'))
    E=json.load(open(f'envoy-{g}.json'))
    for l in E['static_resources']['listeners']:
        c=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']['concurrency_limit_params']
        if X[l['name']]: c['max_concurrency_limit']=X[l['name']]
    json.dump(E,open(f'envoy-{g}.json','w'))
