import json, sys; sys.path.insert(0, "../.."); import formula as fo  # run here, with trace.json being trace_azure.json
fo.LAM=.56
T=json.load(open("trace.json")); A=json.load(open("../../../../envoy-check/envoy-remedy/trace_ordered.json"))
def line(n,v):
    m=sum(v)/len(v); s=sorted(x/m*80 for x in v); r=[]
    for q in(.9,.5):
        true=s[int(q*len(s))]
        for N in(50,500,2000): r.append(1.25*fo.predict(s,N,q)[0]/true)
    print(f"{n:22s}"+"".join(f"{x:7.2f}" for x in r))
print("reading x 1.25 / true value     p90: N=50 500 2000 | p50: 50 500 2000")
for i,k in enumerate(T): line(f"F{i+1}",T[k])
for k in A:
    if any(x in k for x in("snPE","KLH0","KraG","XkZl","z83F","FME9","z23n","O5mu")): line(k[-10:],A[k])
