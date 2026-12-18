# Probe length on a 500-worker server with the requests already in flight included (the first model left them out).
# At the start 350 are in flight with stationary residual times; only 50 may be in flight; new ones are admitted when a slot frees; the probe ends after N NEW completions.
import json,heapq,random,statistics as st,bisect,itertools
T=json.load(open('trace.json')); rate=.7*500/80.
def probe(v,cum,N,m=50,A=350):
    def resid(): x=v[min(bisect.bisect_left(cum,random.random()*cum[-1]),len(v)-1)]; return random.random()*x
    h=[(resid(),0) for _ in range(A)]; heapq.heapify(h); n=A; done=0; t=0
    while True:
        t,new=heapq.heappop(h); n-=1; done+=new
        if done>=N: return t
        while n<m: heapq.heappush(h,(t+random.choice(v),1)); n+=1
if __name__=='__main__':
    print('service                probe ms (median, mean, p90) and % refused by the probe alone: N=100 | N=500')
    for k,v in T.items():
        mu=sum(v)/len(v); v=sorted(x*80/mu for x in v); cum=list(itertools.accumulate(v)); random.seed(2); o=[]
        for N in(100,500):
            w=sorted(probe(v,cum,N) for _ in range(400)); o.append(f'{w[200]:7.0f} {st.mean(w):7.0f} {w[360]:7.0f} {100*st.mean(w)/64500*(1-50/350):6.2f}%')
        print(f'{k:22s}',' | '.join(o))
