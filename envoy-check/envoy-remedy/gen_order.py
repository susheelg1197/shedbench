import re
import json,copy
base=json.load(open('../envoy-trace/envoy.json')); S=base['static_resources']
def mk(g,arms):
    c=copy.deepcopy(base); L=[];C=[];out=[]
    for i,(name,shape,kind,phases) in enumerate(arms):
        l=copy.deepcopy(S['listeners'][0]); k=copy.deepcopy(S['clusters'][0]); old=l['name']
        t=json.dumps(l).replace(old,name).replace('"port_value": 10000',f'"port_value": {10000+i}'); l=json.loads(t)
        k=json.loads(json.dumps(k).replace(old,name).replace('"port_value": 11000',f'"port_value": {11000+i}'))
        f=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']; m=f['gradient_controller_config']['min_rtt_calc_params']
        gc=f['gradient_controller_config']
        for tag,v in re.findall(r'([fm])(\d+)',kind):
            if tag=='f': gc['concurrency_limit_params']['min_concurrency_limit']=int(v)
            else: m['min_concurrency']=int(v)
        kind=re.sub(r'[fm]\d+','',kind)
        if kind=='off': f['enabled']['default_value']=False; f['enabled']['runtime_key']='off.'+name
        elif kind.startswith('rc'): m['request_count']=int(kind[2:])
        elif kind.startswith('buf'): m['buffer']={'value':int(kind[3:])}
        else: assert kind=='docs'
        L.append(l);C.append(k);out.append(dict(Name=name,Port=10000+i,Phases=phases,**shape))
    c['static_resources']={**S,'listeners':L,'clusters':C}
    json.dump(c,open(f'envoy-{g}.json','w')); json.dump(out,open(f'arms-{g}.json','w'))


T=json.load(open('trace.json')); bad=[k for k in T if any(x in k for x in('snPEbQbBcv','KLH0K5XWXZ','KraG_YzyRm','z23nSeWGhG','FME9Tstnuy','O5munyZNVT','z83FDS020F','XkZlXZsTX8'))]; assert len(bad)==8
a=[(k.split('/')[1][:3]+'_'+q,dict(Trace=k,Ordered=True),q,[[930,.7]]) for q in('docs','rc500f51m51','off') for k in bad]
for i in range(5): mk(f'order{i}',a[i::5])
