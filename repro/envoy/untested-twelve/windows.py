# Baselines the defaults (3 requests at a time, 50 samples, median) would learn, 300 simulated windows per service. Needs both traces, see ../second-trace.
import json,random,sys,glob,collections,statistics as st
import heapq
def window(sv,cum,rate,m,N,W=64,mean=.08):
    n=0;t=random.expovariate(1)
    while t<rate*mean: n+=1;t+=random.expovariate(1)
    q=[(s*random.random(),0,s) for s in random.choices(sv,weights=sv,k=min(n,W))] if n else []
    heapq.heapify(q);t=0;done=[]
    while True:
        t+=random.expovariate(rate)
        while q and q[0][0]<=t:
            e,new,s=heapq.heappop(q)
            if new: done.append(s)
            if len(done)>=N: return sorted(done)
        if len(q)<m: s=random.choice(sv); heapq.heappush(q,(t+s,1,s))
A=json.load(open("../../../envoy-check/envoy-remedy/trace_ordered.json")); Z=json.load(open("../second-trace/trace_azure.json"))
done=("snPE","VMyh","qZBC","z83F","XkZl","KLH0","KraG"); i=0; random.seed(3); rows=[]
for src in(A,Z):
    for j,(k,v) in enumerate(src.items()):
        n=k.split("/")[1]
        if src is Z: tag="F%d"%(j+1)
        elif n[:4] in done: tag=n[:3]
        else: tag="T%02d"%i;i+=1
        m=sum(v)/len(v); sv=[x/m*.08 for x in v]; s=sorted(sv); med=s[len(s)//2]
        B=[window(sv,None,560,3,50)[24] for _ in range(300)]   # N=50, m=3: sample median
        I=[sorted(random.choices(sv,k=50))[24] for _ in range(2000)]
        rows.append((sum(1.25*b<med for b in B)/len(B),tag,st.median(B)/med,sum(1.25*b<med for b in I)/len(I)))
for r in sorted(rows,reverse=True): print("%-4s windows with baseline+25%% below true median: %5.1f%%  (independent samples %5.1f%%)  median baseline/true %.2f"%(r[1],100*r[0],100*r[3],r[2]))
