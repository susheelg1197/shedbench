"""How much slower is a step when more tokens are held in memory, at the same number of running requests? Recorded T4 bursts, caching off.
usage (in vllm-kv-admission, after run.sh; needs numpy): python gpu/prefix-caching/held_context.py work/src"""
import os,sys,json,gzip,collections,statistics as st
sys.path[:0]=["gpu/prefix-caching",os.getcwd()]; os.environ["XK"]=sys.argv[1]
import context_clock as C, numpy as np
A=C.A
for w in C.REC:
    X=[]
    for s in ("default","wm0.05","full"):
        for d in range(3):
            log=[];old=A.build
            def build(*x):
                z=old(*x);f=z.schedule
                def schedule(*y,**k):
                    o=f(*y,**k);v=o.num_scheduled_tokens;log.append((len(v),sum(n for n in v.values() if n>1),sum(z.requests[r].num_computed_tokens for r in v)));return o
                z.schedule=schedule;return z
            A.build=build
            A.simulate(s,[(0,p,o,o) for p,o in C.R.requests(w,d,128)],blocks=2048,max_len=4096,prefix_caching=False);A.build=old
            L=json.load(gzip.open(f"{C.REC[w]}/main-sync-{s}-1x-s{d}-n128.json.gz","rt"));assert len(L)==len(log)
            X+=[(n,c/1e3,1e3*(b[0]-a[0]),s) for (n,m,c),a,b in zip(log,L,L[1:]) if m==0]
    g=collections.defaultdict(list)
    for x in X:g[x[0]].append(x)
    dx=[];dy=[]
    for n,v in g.items():
        if len(v)<20:continue
        mc,mt=st.mean(x[1] for x in v),st.median(x[2] for x in v)
        for x in v:
            if abs(x[2]-mt)<15:dx.append(x[1]-mc);dy.append(x[2]-mt)
    b=np.dot(dx,dy)/np.dot(dx,dx)
    print(w,"ms per 1,000 context tokens at a fixed number of requests: %.2f"%b,"r %.2f"%np.corrcoef(dx,dy)[0,1],len(dx),"steps; mean step %.1f ms"%st.mean(x[2] for x in X),{s:round(st.mean(x[1] for x in X if x[3]==s),1) for s in("default","wm0.05","full")})
