# Settings proposed as defaults in envoyproxy/gateway PR 10413 and istio/api PR 3661 (= Envoy's own defaults):
# p50, buffer 25%, interval 60s, request_count 50, min_concurrency 3, min limit unset, max 1000, update 100 ms. jitter 10%.
import json,copy
base=json.load(open('../envoy-trace/envoy.json')); S=base['static_resources']
T=json.load(open('trace.json'))
pick=lambda x:[k for k in T if x in k][0]
services=[pick(x) for x in('snPEbQbBcv','KLH0K5XWXZ','KraG_YzyRm','XkZlXZsTX8','z83FDS020F','qZBCJ-X_MI','VMyh749EU9')]
kinds={'gw':{}, 'gwF':{'f':51}, 'gwFM':{'f':51,'m':51}, 'gwFMN':{'f':51,'m':51,'n':500}}
arms=[(k.split('/')[1][:3]+'_'+q,k,o) for q,o in kinds.items() for k in services]
def mk(g,arms,secs):
    L=[];C=[];out=[]
    for i,(name,trace,o) in enumerate(arms):
        l=copy.deepcopy(S['listeners'][0]); old=l['name']
        l=json.loads(json.dumps(l).replace(old,name).replace('"port_value": 10000',f'"port_value": {10000+i}'))
        k=json.loads(json.dumps(S['clusters'][0]).replace(old,name).replace('"port_value": 11000',f'"port_value": {11000+i}'))
        gc=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']
        gc['sample_aggregate_percentile']={'value':50}
        gc['concurrency_limit_params']={'concurrency_update_interval':'0.1s'}
        if 'f' in o: gc['concurrency_limit_params']['min_concurrency_limit']=o['f']
        gc['min_rtt_calc_params']={'jitter':{'value':10},'interval':'60s','request_count':o.get('n',50),'min_concurrency':o.get('m',3)}
        L.append(l);C.append(k);out.append(dict(Name=name,Port=10000+i,Phases=[[secs,.7]],Trace=trace,Ordered=True))
    json.dump({**base,'static_resources':{**S,'listeners':L,'clusters':C}},open(f'envoy-{g}.json','w')); json.dump(out,open(f'arms-{g}.json','w'))
for i in range(6): mk(f'gw{i}',arms[i::6],930)
mk('gwtrial',[arms[0],arms[7],arms[14],arms[21]],75)
