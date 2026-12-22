# Predicted refusals caused by the measurement itself, no fitted constants. Monte Carlo of one window, Envoy 1.40.2 rules (source read):
# at the start the limit drops to m; requests already running still hold places but their samples are not counted;
# the window ends after N new requests finish; then the old limit is restored. Interval 60 s + 0-10% jitter.
import json,random,heapq,sys
T=json.load(open('trace.json')); random.seed(7)
def window(sv,load,m,N,W=64):
    rate=load*W/0.080; cum=sorted(sv); 
    n=0                                            # running requests at the start: Poisson(load*W), residual lives
    t=random.expovariate(1)
    while t<load*W: n+=1; t+=random.expovariate(1)
    n=min(n,W)
    old=[(s*random.random(),0) for s in random.choices(sv,weights=sv,k=n)]
    q=old; heapq.heapify(q); t=0; done=0; blocked=0; offered=0
    while True:
        t+=random.expovariate(rate)
        while q and q[0][0]<=t:
            e,new=heapq.heappop(q); done+=new
            if done>=N: return e,blocked,offered
        offered+=1
        if len(q)>=m: blocked+=1
        else: heapq.heappush(q,(t+random.choice(sv),1))
if __name__=='__main__':
    print('service        m   N  window s  refused % from probes (70% load)')
    for x in('snPEbQbBcv','KLH0K5XWXZ','KraG_YzyRm','XkZlXZsTX8','z83FDS020F','qZBCJ-X_MI','VMyh749EU9'):
        k=[k for k in T if x in k][0]; mean=sum(T[k])/len(T[k]); sv=[v/mean*0.080 for v in T[k]]
        for m,N in((3,50),(51,50),(51,500)):
            R=[window(sv,.7,m,N) for _ in range(400)]; w=sum(r[0] for r in R)/len(R); b=sum(r[1] for r in R)/len(R)
            print(f'{x[:3]:12s} {m:3d} {N:4d} {w:8.2f} {100*b/(560*(63+w)):8.2f}')
