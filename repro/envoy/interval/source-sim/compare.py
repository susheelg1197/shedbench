import os,subprocess as sp,statistics as st,sys
from concurrent.futures import ThreadPoolExecutor as P
B=sys.argv[1]; T=sys.argv[2]; tr=lambda n:"const" if n=="even" else f"{T}/tr_{n}.txt"
def one(a): v,iv,load,x,t,s,d=a; return list(map(float,sp.check_output([f"{B}/{v}/run",str(load),str(x),tr(t),str(s),str(d)],text=True,env={**os.environ,"INTERVAL":str(iv)}).split()))
C=[(iv,.35,x,t,1600) for iv in(60,300) for t in("even","VMy") for x in(1.5,1.8,2.5)]+[(iv,2,1,t,1800) for iv in(60,300) for t in("even","VMy")]+[(iv,.7,1,t,2700) for iv in(60,300) for t in("VMy","snP","T01","T10")]
if len(sys.argv)>3: C=[c for c in C if c[3] in sys.argv[3].split(",")]
with P(8) as p:
    J={(c,v):[p.submit(one,(v,c[0],c[1],c[2],c[3],s,c[4])) for s in range(1,9)] for c in C for v in("now","capped")}
    for c in C:
        o=[]
        for v in("now","capped"):
            r=[f.result() for f in J[c,v]]; g=lambda i,f="%.1f":f%min(q[i] for q in r)+" to "+f%max(q[i] for q in r)
            o.append(f"over after {g(2,'%.0f')} s, limit {g(3,'%.0f')}, lost {g(4)} s" if c[1]==.35 else f"served {g(1)}%" if c[1]==2 else f"refused {g(0,'%.2f')}%, mean {st.mean(q[0] for q in r):.2f}")
        print(f"| {c[0]} s | load {c[1]}, x{c[2]}, {c[3]} | {o[0]} | {o[1]} |",flush=True)
