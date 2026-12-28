import json, random, statistics as st, sys
sys.path.insert(0, "..")  # run here, with trace.json being trace_azure.json
import probe_cost as pc, formula as fo
T=pc.T; out={}
print("function                    m   N  window s  refused %, calculated | N: p90 true, calculated at close (ms, 70% load)")
for i,k in enumerate(T):
    v=T[k]; m=sum(v)/len(v); sv=[x/m*.080 for x in v]; s=sorted(x/m*80 for x in v); random.seed(7); r={}
    for a,N in((3,50),(50,50),(50,500),(51,500)):
        R=[pc.window(sv,.7,a,N) for _ in range(400)]; w=st.mean(x[0] for x in R); b=st.mean(x[1] for x in R); r[f"{a},{N}"]=100*b/(560*(63+w)); print(f"F{i+1} {k} {a:3d} {N:4d} {w:8.2f} {r[f'{a},{N}']:8.2f}")
    fo.LAM=.56; p={N:fo.predict(s,N) for N in(50,500)}; q=s[int(.9*len(s))]
    print(f"   p90 true {q:.0f}, N=50 reads {p[50][0]:.0f}, N=500 reads {p[500][0]:.0f}; share of true: {p[50][0]/q:.2f} {p[500][0]/q:.2f}; cv {st.pstdev(s)/80:.1f}, max {s[-1]/1000:.1f} s")
