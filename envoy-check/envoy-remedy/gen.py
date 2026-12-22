import json,copy
base=json.load(open('../envoy-trace/envoy.json')); S=base['static_resources']
def mk(g,arms):
    c=copy.deepcopy(base); L=[];C=[];out=[]
    for i,(name,shape,kind,phases) in enumerate(arms):
        l=copy.deepcopy(S['listeners'][0]); k=copy.deepcopy(S['clusters'][0]); old=l['name']
        t=json.dumps(l).replace(old,name).replace('"port_value": 10000',f'"port_value": {10000+i}'); l=json.loads(t)
        k=json.loads(json.dumps(k).replace(old,name).replace('"port_value": 11000',f'"port_value": {11000+i}'))
        f=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']; m=f['gradient_controller_config']['min_rtt_calc_params']
        if kind=='off': f['enabled']['default_value']=False; f['enabled']['runtime_key']='off.'+name
        elif kind.startswith('rc'): m['request_count']=int(kind[2:])
        elif kind.startswith('buf'): m['buffer']={'value':int(kind[3:])}
        else: assert kind=='docs'
        L.append(l);C.append(k);out.append(dict(Name=name,Port=10000+i,Phases=phases,**shape))
    c['static_resources']={**S,'listeners':L,'clusters':C}
    json.dump(c,open(f'envoy-{g}.json','w')); json.dump(out,open(f'arms-{g}.json','w'))
T=json.load(open('trace.json'))
sh={'s10':dict(Sigma=1.0)}
for k,n in(('MS_51052/snPEbQbBcv','snP'),('MS_15600/KLH0K5XWXZ','KLH'),('MS_15934/z23nSeWGhG','z23')): assert k in T; sh[n]=dict(Trace=k)
P=[[330,.7],[210,1.5],[360,.7]]
for g,n in enumerate(sh): mk(f'over{g}',[(f'{n}_{k}',sh[n],k,P) for k in('off','docs','rc200','rc500','buf50')])
bad=[k for k in T if any(x in k for x in('snPEbQbBcv','KLH0K5XWXZ','KraG_YzyRm','z23nSeWGhG','FME9Tstnuy','O5munyZNVT','z83FDS020F','XkZlXZsTX8'))]; assert len(bad)==8,bad
H=[[930,.7]]; a=[(k.replace('/','_')+f'_r{r}',dict(Trace=k),'docs',H) for r in(1,2,3) for k in bad]+[('off_snP',sh['snP'],'off',H)]
for g in range(5): mk(f'rep{g}',a[g::5])
mk('trial',[(f's10_{k}',sh['s10'],k,[[40,.7],[40,1.5],[40,.7]]) for k in('off','docs','rc200','rc500','buf50')])
