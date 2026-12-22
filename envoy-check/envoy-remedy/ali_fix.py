# Candidate settings for a 500-worker server: probe limit m and count N, p60, buffer 25%. Arrivals at 70% load; those that find no slot are refused.
# Output: baseline/true p60 (median, 5th percentile over probes) and share refused by the probe alone. Below about 0.8 the limit cannot recover.
import json,heapq,random,bisect,itertools,statistics as st
T=json.load(open('trace.json')); lam=.7*500/80.
def probe(v,cum,N,m,A=350):
    h=[]
    for _ in range(A): x=v[min(bisect.bisect_left(cum,random.random()*cum[-1]),len(v)-1)]; h.append((random.random()*x,0,0))
    heapq.heapify(h); s=[]; ref=0; t=random.expovariate(lam)
    while True:
        while h and h[0][0]<=t:
            e,new,x=heapq.heappop(h)
            if new:
                s.append(x)
                if len(s)>=N: return sorted(s)[int(.6*N)],ref
        if len(h)<m: x=random.choice(v); heapq.heappush(h,(t+x,1,x))
        else: ref+=1
        t+=random.expovariate(lam)
if __name__=='__main__':
    C=[(50,100),(50,500),(400,500),(400,1000),(400,2000)]
    print('service                '+' | '.join(f'm={m} N={N}'.center(21) for m,N in C))
    worst={c:[9,0] for c in C}
    for k,v in T.items():
        mu=sum(v)/len(v); v=sorted(x*80/mu for x in v); cum=list(itertools.accumulate(v)); p=v[int(.6*len(v))]; random.seed(3); o=[]
        for c in C:
            r=[probe(v,cum,c[1],c[0]) for _ in range(40)]; b=sorted(x[0]/p for x in r); f=100*st.mean(x[1] for x in r)/(lam*64500)
            o.append(f'{b[20]:.2f} {b[2]:.2f} {f:6.2f}%'.center(21)); worst[c]=[min(worst[c][0],b[2]),max(worst[c][1],f)]
        print(f'{k:22s}',' | '.join(o))
    print('worst                 ',' | '.join(f'     {a:.2f} {f:6.2f}%'.center(21) for a,f in worst.values()))
