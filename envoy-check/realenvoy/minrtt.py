import sys,math,statistics as st,collections
d=collections.defaultdict(list)
for x in open(f'minrtt-{sys.argv[1]}.raw'):
    k,v=x.rsplit(':',1);n=k.split('.')[1];v=int(v)
    if v and (not d[n] or d[n][-1]!=v): d[n].append(v)
print("Baselines computed by real Envoy; ratio to the true service-time p90 (repeats of the same ms value are merged)")
for n,v in d.items():
    s=1.0 if n.startswith('s10') else .5
    t=80*math.exp(1.2815516*s-s*s/2)
    print(f"{n:20s} n={len(v):4d} true p90 {t:.0f} ms, median minRTT {st.median(v):.0f} ms, ratio {st.median(v)/t:.2f}, share below 0.8x: {sum(x<.8*t for x in v)/len(v):.0%}")
