# Splits refusals (rq_blocked deltas, 0.2 s samples) by whether Envoy's minRTT probe was active.
# over* groups: only the first 330 s phase (load 0.7); rep*: whole run.
import glob,collections,statistics as st
print(f"{'arm':28s} {'blocked':>8s} {'probe':>6s} {'edge':>6s} {'normal':>6s} {'time in probe':>13s} {'limit p50':>9s} {'minrtt min/p50/max ms':>24s}")
agg=collections.Counter()
for f in sorted(glob.glob('scrape-over?.raw')+glob.glob('scrape-rep?.raw')):
    over='over' in f; d=collections.defaultdict(list)
    for l in open(f):
        p=l.split()
        if len(p)!=6: continue
        t=float(p[0])
        if 35<t and (not over or t<330): d[p[1]].append((t,)+tuple(float(x) for x in p[2:]))
    for a,r in sorted(d.items()):
        if 'off' in a: continue
        c=collections.Counter()
        for x,y in zip(r,r[1:]):
            k={2:'probe',1:'edge',0:'normal'}[int(x[2])+int(y[2])]
            c[k]+=y[1]-x[1]; c['t'+k]+=y[0]-x[0]
        n=sum(c[k] for k in('probe','edge','normal')) or 1
        T=c['tprobe']+c['tedge']+c['tnormal']
        lim=st.median([x[3] for x in r if x[2]==0] or [0]); m=sorted(x[4] for x in r if x[4]>0)
        print(f"{a:28s} {n:8.0f} {100*c['probe']/n:5.1f}% {100*c['edge']/n:5.1f}% {100*c['normal']/n:5.1f}% {100*c['tprobe']/T:6.1f}+{100*c['tedge']/T:4.1f}% {lim:9.0f}  {m[0]:.0f}/{st.median(m):.0f}/{m[-1]:.0f}  n={len(r)}")
        if not over:
            for k in('probe','edge','normal'): agg[k]+=c[k]
s=sum(agg.values()); print('repeats pooled:',{k:f"{100*v/s:.1f}%" for k,v in agg.items()})
