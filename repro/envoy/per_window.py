# Baseline counted once per measuring window (each change of min_rtt), not per unit of time.
import collections,statistics as st,json
sim={}
for l in open('window_sim.txt'):
    p=l.split()
    if 'cap50' in p: sim[p[0]]=(int(p[2]),float(p[4]),float(p[7]))
pool=collections.defaultdict(list); rows=[]
for g in ['over0','over1','over2','over3','rep0','rep1','rep2','rep3','rep4']:
    d=collections.defaultdict(list)
    for l in open(f'scrape-{g}.raw'):
        p=l.split()
        if len(p)==6 and p[1] in sim and 35<float(p[0])<(330 if 'over' in g else 1e9) and float(p[5])>0: d[p[1]].append((float(p[0]),float(p[5])))
    for a,r in d.items():
        w=[(y[0],y[1]) for x,y in zip(r,r[1:]) if y[1]!=x[1]]
        low=[b[0]-a_[0] for a_,b in zip(w,w[1:]) if a_[1]<st.median([z[1] for z in w])]; hi=[b[0]-a_[0] for a_,b in zip(w,w[1:]) if a_[1]>=st.median([z[1] for z in w])]
        N,f,s=sim[a]; m=st.median(z[1] for z in w); rows.append((a,N,len(w),f,s,m,st.median(x[1] for x in r),st.median(low or [0]),st.median(hi or [0])))
print(f"{'arm':28s} {'N':>4s} {'windows':>7s} {'formula':>7s} {'sim':>5s} {'per window':>10s} {'over time':>9s} {'low lasts s':>11s} {'high lasts s':>12s}")
for r in rows: print(f"{r[0]:28s} {r[1]:4d} {r[2]:7d} {r[3]:7.0f} {r[4]:5.0f} {r[5]:10.0f} {r[6]:9.0f} {r[7]:11.0f} {r[8]:12.0f}")
for n,i in(('formula',3),('sim',4)):
    e=[r[i]/r[5]-1 for r in rows]; print(f'{n} vs per-window Envoy: median abs error {100*st.median(map(abs,e)):.0f}%, range {100*min(e):+.0f}% to {100*max(e):+.0f}%')
