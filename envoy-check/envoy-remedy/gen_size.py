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

T=json.load(open('trace.json')); ph=[[450,.7],[450,.9],[210,1.5]]
for i,(W,n,sub) in enumerate([(16,'snP','snPEbQbBcv'),(16,'Kra','KraG_YzyRm'),(128,'snP','snPEbQbBcv'),(128,'Kra','KraG_YzyRm')]):
    q=int(.8*W); k=next(x for x in T if sub in x)
    mk(f'size{i}',[(f'{n}{W}_{a}',dict(Trace=k,Workers=W),a,ph) for a in('off','docs','rc500f50',f'rc500f{q}',f'rc500f{q}m{q}')])
