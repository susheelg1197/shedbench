# Same window as formula.py but simulated with Envoy's cap of 50 running requests, starting from steady state.
import heapq,random,statistics as st,json
from formula import lat,LAM
def window(v,N,cap,rng):
    h=[]; now=0.; m=sum(v)/len(v)
    for _ in range(int(LAM*m+.5)):              # requests already running: length-biased, uniform residual
        while True:
            x=rng.choice(v)
            if rng.random()<min(1,x/(4*m)): break
        heapq.heappush(h,(x*rng.random(),0,0.))
    got=[]
    while True:
        now+=rng.expovariate(LAM)
        while h and h[0][0]<=now:
            _,new,x=heapq.heappop(h)
            if new: got.append(x)
            if len(got)>=N: return sorted(got)[int(.9*N)]
        if len(h)<cap: x=rng.choice(v); heapq.heappush(h,(now+x,1,x))
obs={}
for l in open('formula.txt'):
    p=l.split()
    if len(p)==6 and p[1].isdigit(): obs[p[0]]=(int(p[1]),float(p[3]),float(p[4]))
rng=random.Random(2); E=[]; E2=[]; seen={}
for g in ['over0','over1','over2','over3','rep0','rep1','rep2','rep3','rep4']:
    for a in json.load(open(f'arms-{g}.json')):
        if a['Name'] not in obs: continue
        N,f,o=obs[a['Name']]; key=(a.get('Trace') or 's',N)
        if key not in seen:
            v=lat(a); seen[key]=[st.median(window(v,N,c,rng) for _ in range(400)) for c in(50,10**9)]
        s,u=seen[key]; E.append(s/o-1); E2.append(u/o-1)
        print(f"{a['Name']:28s} N {N:4d} formula {f:4.0f}  simulated cap50 {s:4.0f}  no cap {u:4.0f}  Envoy {o:4.0f}")
for n,e in(('cap 50',E),('no cap',E2)): print(f"{n}: median abs error {100*st.median(map(abs,e)):.0f}%, range {100*min(e):+.0f}% to {100*max(e):+.0f}%")
