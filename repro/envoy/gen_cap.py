# Review of Dec 17: changing capacity, a generous fixed limit, and interfaces B and C without the calls of 29 s and more.
import json
src=open('gen_gw.py').read().split("for i in range(6)")[0]; exec(src)
K={'adapt51':{'f':51,'m':51},'fix51':{'f':51,'m':51,'x':51},'fix80':{'f':80,'m':80,'x':80},'fix160':{'f':160,'m':160,'x':160}}
def go(g,arms,**up):  # arms: name, trace key, settings, workers
    mk(g,[(n,k,o) for n,k,o,w in arms],930); A=json.load(open(f'arms-{g}.json')); E=json.load(open(f'envoy-{g}.json'))
    for y,(n,k,o,w) in zip(A,arms): y['Workers']=w; y.update(up)
    for l,(n,k,o,w) in zip(E['static_resources']['listeners'],arms):
        c=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']
        if 'x' in o: c['concurrency_limit_params']['max_concurrency_limit']=o['x']
        if 'ali' in o:
            c['sample_aggregate_percentile']={'value':60}; c['concurrency_limit_params']={'max_concurrency_limit':500,'concurrency_update_interval':'15s'}
            c['min_rtt_calc_params']={'jitter':{'value':15},'interval':'60s','request_count':100,'min_concurrency':50,'buffer':{'value':25}}
    json.dump(A,open(f'arms-{g}.json','w')); json.dump(E,open(f'envoy-{g}.json','w'))
A_,B,C=pick('snPEbQbBcv'),pick('KLH0K5XWXZ'),pick('KraG_YzyRm')
for i,k in enumerate((A_,C)):
    a=[(k.split('/')[1][:3]+'_'+q,k,o,64) for q,o in K.items()]
    for r,b in(('',a[i:]+a[:i]),('r1',(a[i:]+a[:i])[::-1])): go(f'cap{i}{r}',b,Phases=[[330,.7]]*3,Steps=[[330,32],[660,64]])
go('f160',[(f"{k.split('/')[1][:3]}{w}_fix160",k,K['fix160'],w) for w in(64,128) for k in(A_,C)],Phases=[[330,.7],[330,.9],[210,1.5],[240,.7]])
go('nt0',[('KLHcut_gw',B+'|nt',{},64),('Kracut_gw',C+'|nt',{},64)])
go('nt1',[('KLHcut_ali',B+'|nt',{'ali':1},500),('Kracut_ali',C+'|nt',{'ali':1},500)],Phases=[[330,.7],[600,.7]])
