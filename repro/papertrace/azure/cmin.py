import csv,collections,random,statistics as st,math
R=collections.defaultdict(list)
for t,s,i,x in csv.reader(open("all_passing.csv")): R[s+"/"+i].append(float(x))
random.seed(11); print("function                     calls  mean ms     CV   p0.1  p50   CVmin  CVmean  smallest five, ms")
for k in sorted(R,key=lambda k:st.pstdev(R[k])/st.mean(R[k])):
    v=R[k]; m=[];a=[]
    for _ in range(3000):
        w=random.choices(v,k=560); w=[x+random.random()-.5 for x in w]; m.append(max(min(w),.05)); a.append(sum(w)/560)
    s=sorted(v); print(f"{k:26s} {len(v):7d} {st.mean(v):8.1f} {st.pstdev(v)/st.mean(v):6.2f} {s[int(.001*(len(s)-1))]:6.0f} {s[len(s)//2]:5.0f} {st.pstdev(m)/st.mean(m):7.3f} {st.pstdev(a)/st.mean(a):7.3f}  {s[:5]}")
