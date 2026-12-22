# Repeats of the probe sweep (2 more) and of gw + gwFM (1 more). Arrival seed depends on the slot, so arms are rotated to get new arrival patterns.
import json
def group(g): return json.load(open(f'envoy-{g}.json')),json.load(open(f'arms-{g}.json'))
def entry(E,A,i): return E['static_resources']['listeners'][i],E['static_resources']['clusters'][i],A[i]
def write(g,base,items):
    L=[];C=[];O=[]
    for j,(l,c,a) in enumerate(items):
        p=a['Port']; L.append(json.loads(json.dumps(l).replace(f'"port_value": {p}',f'"port_value": {10000+j}')))
        C.append(json.loads(json.dumps(c).replace(f'"port_value": {p+1000}',f'"port_value": {11000+j}'))); O.append({**a,'Port':10000+j})
    json.dump({**base,'static_resources':{**base['static_resources'],'listeners':L,'clusters':C}},open(f'envoy-{g}.json','w')); json.dump(O,open(f'arms-{g}.json','w'))
    assert len({l['address']['socket_address']['port_value'] for l in L})==len(L)
for r in(1,2):
    for i in range(3):
        E,A=group(f'probe{i}'); it=[entry(E,A,k) for k in range(len(A))]; s=2*r
        write(f'probe{i}r{r}',E,it[s:]+it[:s])
P=[]
for i in range(6):
    E,A=group(f'gw{i}'); P+=[entry(E,A,k) for k in range(len(A)) if A[k]['Name'].split('_')[1] in('gw','gwFM')]
P.sort(key=lambda x:x[2]['Name']); assert len(P)==14
for i in range(3): write(f'gwr{i}',E,P[i::3])
