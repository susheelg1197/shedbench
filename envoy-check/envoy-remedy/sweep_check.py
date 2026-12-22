import collections,statistics as st
pred={}
for l in open('sweep_prediction.txt'):
    if ' N=' in l:
        a,r=l.split(' loads'); s,n=a.split(' N='); pred[s.strip(),int(n)]=[float(x) for x in r.split(':')[1].split('true')[0].split()]
E=[]; LD=(.3,.5,.7,.9)
print('arm  N  load  predicted  per-window median (n windows)  error')
for g in range(3):
    d=collections.defaultdict(list)
    for l in open(f'scrape-sweep{g}.raw'):
        p=l.split()
        if len(p)==6 and float(p[5])>0: d[p[1]].append((float(p[0]),float(p[5])))
    for a,r in sorted(d.items()):
        s,q=a.split('_')
        if q=='off': continue
        N=50 if q=='docs' else int(q[2:]); w=[y for x,y in zip(r,r[1:]) if y[1]!=x[1]]
        for i,ld in enumerate(LD):
            z=[y[1] for y in w if 300*i+35<y[0]<300*(i+1)+5]
            if not z: print(a,ld,'no windows'); continue
            m=st.median(z); e=pred[s,N][i]/m-1; E.append((ld,N,e)); print(f'{s} {N:4d} {ld} {pred[s,N][i]:7.0f} {m:7.0f} ({len(z)}) {100*e:+.0f}%  readings {min(z):.0f}-{max(z):.0f}')
def q(x): return f'median abs {100*st.median(map(abs,x)):.0f}%, range {100*min(x):+.0f}% to {100*max(x):+.0f}% (n={len(x)})'
print('ALL',q([e for *_,e in E]))
for ld in LD: print('load',ld,q([e for l,_,e in E if l==ld]))
for N in(50,100,200,500): print('N',N,q([e for _,n,e in E if n==N]))
