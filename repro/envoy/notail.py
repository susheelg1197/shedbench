# Calculated loss with Envoy's defaults (m=3, N=50) and with the cloud example (500 workers, m=50, N=100), with and without the calls of 29 s and more.
import json,random,probe_cost as p,ali_drain as a,itertools
T=json.load(open('trace.json')); print('interface  raw mean ms  defaults %  cloud example %')
for x in('KLH0K5XWXZ','KraG_YzyRm'):
    k=[k for k in T if x in k][0]
    for n,v in((x[:3],T[k]),(x[:3]+' cut',[y for y in T[k] if y<29000])):
        mu=sum(v)/len(v); s=[y/mu*.080 for y in v]; R=[p.window(s,.7,3,50) for _ in range(400)]; w=sum(r[0] for r in R)/400; b=sum(r[1] for r in R)/400
        u=sorted(y/mu*80 for y in v); c=list(itertools.accumulate(u)); q=sum(a.probe(u,c,100) for _ in range(400))/400
        print(f'{n:10s} {mu:8.1f} {100*b/(560*(63+w)):10.2f} {100*q/64500*(1-50/350):12.2f}')
print('all interfaces, defaults, at their own mean instead of 80 ms')
for k,v in T.items():
    s=[y/1000 for y in v]; mu=sum(s)/len(s); R=[]
    for _ in range(200):
        # window() assumes an 80 ms mean for the arrival rate: scale time
        z=p.window([y/mu*.080 for y in s],.7,3,50); R.append((z[0]*mu/.080,z[1]))
    w=sum(r[0] for r in R)/200; b=sum(r[1] for r in R)/200
    print(f'{k:22s} {1000*mu:7.0f} ms {100*b/(44.8/mu*(63+w)):7.2f}')
