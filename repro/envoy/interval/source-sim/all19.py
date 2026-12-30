import sys,os,glob,subprocess as sp,statistics as st
from concurrent.futures import ThreadPoolExecutor as P
B,T=sys.argv[1:3]; F=[f for f in sorted(glob.glob(T+"/tr_*.txt")) if not os.path.islink(f)]
def one(v,f,s): return float(sp.check_output([f"{B}/{v}/run",".7","1",f,str(s),"2700"],text=True,env={**os.environ,"INTERVAL":"60"}).split()[0])
R=[]
with P(8) as p:
    J={(v,f):[p.submit(one,v,f,s) for s in range(1,9)] for f in F for v in("now","capped")}
    for f in F: R.append((os.path.basename(f)[3:-4],*[[x.result() for x in J[v,f]] for v in("now","capped")]))
print("| Service | Now: mean (lowest to highest seed) | Capped | Change, points |\n|---|---|---|---|")
g=lambda r:f"{st.mean(r):.2f}% ({min(r):.2f} to {max(r):.2f})"
for n,a,b in sorted(R,key=lambda r:-st.mean(r[1])): print(f"| {n} | {g(a)} | {g(b)} | {st.mean(b)-st.mean(a):+.2f} |")
d=[(n,st.mean(b)-st.mean(a),st.mean(a)) for n,a,b in R]
print(f"\n{len(R)} services. W1",max(x[1] for x in d)<=.5,"| W2",all(x[1]<0 for x in d if x[2]>=4),"| W3",max(max(b) for _,a,b in R)<max(max(a) for _,a,b in R),f"| mean of all: {st.mean(x[2] for x in d):.2f} to {st.mean(x[1]+x[2] for x in d):.2f}%")
