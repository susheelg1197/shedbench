# Alibaba Cloud guide settings (p60, max 500, update 15 s, probe every 60 s, N=100, m=50, buffer 25%) on the guide's own server size: 500 at once, 70% load.
# Probe: 50 in flight, each completion replaced at once (arrivals far exceed what the probe admits); baseline = p60 of the first N completions.
# Then 3 updates per minute L <- min(500, gL+sqrt(gL)), g = 1.25*baseline/true p60 clipped to 0.5..2; refusals = Erlang B with limit L and 350 offered.
import json,heapq,random,math,statistics as st
T=json.load(open('trace.json')); A=350.
B=[1.]
for c in range(1,501): B.append(A*B[-1]/(c+A*B[-1]))
def probe(v,N,m=50):
    h=[random.choice(v) for _ in range(m)]; heapq.heapify(h); s=[]; now=0
    # response time recorded at completion
    h=[(x,x) for x in h]; heapq.heapify(h)
    while len(s)<N:
        t,x=heapq.heappop(h); s.append(x); y=random.choice(v); heapq.heappush(h,(t+y,y))
    return sorted(s)[int(.6*N)],t
if __name__=='__main__':
    R=[]
    for k,v in T.items():
        mu=sum(v)/len(v); v=[x*80/mu for x in v]; p=sorted(v)[int(.6*len(v))]; o=[]
        for N in(100,500):
            random.seed(1); L=50.; loss=[]; bs=[]; ws=[]; ls=[]
            for c in range(2000):
                b,w=probe(v,N); bs.append(b/p); ws.append(w); g=min(2,max(.5,1.25*b/p))
                for _ in range(3):
                    L=min(500,max(3,g*L+math.sqrt(g*L)))
                    if c>5: loss.append(100*B[int(L)]); ls.append(L)
            cost=100*st.mean(ws)/60000*(1-50/A)
            o+=[st.median(bs),st.mean(loss)+cost,st.median(ls)]
        R.append((o[1],k,o))
    print('service                 N=100: base/p60 refused% limit | N=500')
    for _,k,o in sorted(R,reverse=True): print(f'{k:22s} {o[0]:.2f} {o[1]:6.2f} {o[2]:5.0f} | {o[3]:.2f} {o[4]:6.2f} {o[5]:5.0f}')
