# Episodes where the limit sits at its floor (25) with no probe active; share of refusals inside them.
import collections
for g in range(3):
    d=collections.defaultdict(list)
    for l in open(f'scrape-sweep{g}.raw'):
        p=l.split()
        if len(p)==6: d[p[1]].append([float(p[0])]+[float(x) for x in p[2:]])
    for a,r in sorted(d.items()):
        if 'off' in a: continue
        for i,ld in enumerate((.3,.5,.7,.9)):
            z=[(x,y) for x,y in zip(r,r[1:]) if 300*i+35<y[0]<300*(i+1)+5]
            tot=sum(y[1]-x[1] for x,y in z); fl=lambda y:y[3]<=25 and y[2]==0
            inn=sum(y[1]-x[1] for x,y in z if fl(x) or fl(y)); ep=sum(1 for x,y in z if fl(y) and not fl(x)); s=sum(y[0]-x[0] for x,y in z if fl(y))
            if tot>300: print(f'{a:10s} {ld} blocked {tot:6.0f}  at floor {100*inn/tot:3.0f}%  visits {ep:3d}  seconds {s:5.1f}')
