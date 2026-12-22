# Fixed limits against the adaptive settings (review item 4, Dec 17). 70% 330 s, 90% 330 s, 150% 210 s, 70% 240 s. 64 workers, original order.
# A fixed limit is the same filter with minimum = maximum = probe limit. Run r1 reverses the slot order for new arrival patterns.
src=open('gen_gw.py').read().split("for i in range(6)")[0]; exec(src)
P=[[330,.7],[330,.9],[210,1.5],[240,.7]]
K={'adapt51':{'f':51,'m':51},'fix51':{'f':51,'m':51,'x':51},'fix64':{'f':64,'m':64,'x':64},'fix80':{'f':80,'m':80,'x':80},'gw':{}}
for i,x in enumerate(('snPEbQbBcv','KraG_YzyRm','VMyh749EU9')):
    k=pick(x)
    for r in('','r1'):
        a=[(k.split('/')[1][:3]+'_'+q,k,o) for q,o in K.items()]; a=a[i:]+a[:i]; a=a[::-1] if r else a
        g=f'fixed{i}{r}'; mk(g,a,1); X={n:o.get('x') for n,_,o in a}
        A=json.load(open(f'arms-{g}.json'))
        for y in A: y['Phases']=P
        json.dump(A,open(f'arms-{g}.json','w'))
        E=json.load(open(f'envoy-{g}.json'))
        for l in E['static_resources']['listeners']:
            c=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']['concurrency_limit_params']
            if X[l['name']]: c['max_concurrency_limit']=X[l['name']]
        json.dump(E,open(f'envoy-{g}.json','w'))
