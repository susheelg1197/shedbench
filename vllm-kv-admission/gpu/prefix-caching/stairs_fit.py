import gzip,json,glob,statistics as st,collections,sys,re
P="papers/paper5/gpu/"
SRC={"long":[P+"results-2026-12-26/traces/main-sync-*.gz"],"chat":[P+"results-trace-2026-12-27/traces/main-sync-*.gz"],"steady":[P+"results-steady-2026-12-28/**/main-chat-*.gz"]}
out={}
for w,gl in SRC.items():
    B,Q,seen=collections.defaultdict(list),[],set()
    for g in gl:
        for f in glob.glob(g,recursive=True):
            d=json.load(gzip.open(f,"rt")); L=d["steps"] if isinstance(d,dict) else d
            k=json.dumps(L[:50])
            if k in seen: continue
            seen.add(k)
            for a,b in zip(L,L[1:]):
                dt=b[0]-a[0]
                if len(a)>3 and a[1]+a[2]==0: continue
                if a[2]==0: B[a[1]].append(dt)
                else: Q.append((a[1],a[2],dt))
    f={n:st.median(v) for n,v in B.items() if len(v)>=30 and n>0}; ks=sorted(f); hi=ks[-1]; sl=(f[hi]-f[ks[-10]])/(hi-ks[-10])
    def one(n):
        if n==0: return 0.0
        if n in f: return f[n]
        if n>hi: return f[hi]+max(sl,0)*(n-hi)
        lo=max([x for x in ks if x<n],default=ks[0]); up=min(x for x in ks if x>n); return f[lo]+(f[up]-f[lo])*(n-lo)/max(up-lo,1)
    F=[one(n) for n in range(300)]
    edges=[0,17,64,128,256,384,512,640,768,896,1024,1280,1536,2048,3072,4096,6144,8193]; G=[]
    for lo,up in zip(edges,edges[1:]):
        z=[(q[1],q[2]-F[q[0]]) for q in Q if lo<q[1]<=up]
        if len(z)>=5:
            mx=st.mean(x for x,_ in z); ys=[y for _,y in z]; G.append((mx,st.mean(ys),st.median(ys),len(z)))
    print(w,len(seen),"n max",hi); print("  others: mean / median extra ms / ms per token (count)"); print("  "+"  ".join(f"{x:.0f}: {1000*a:.0f}/{1000*b:.0f}/{1000*a/x:.2f} ({n})" for x,a,b,n in G))
    out[w]=[F,[(0,0)]+[(x,a) for x,a,_,_ in G]]
json.dump(out,open(sys.argv[1],"w"))
