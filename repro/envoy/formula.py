# Predicts the p90 Envoy reads when a window closes after N completions, from the latency distribution and
# arrival rate alone, and compares it with the median min_rtt logged by the real proxy.
# Window opens at 0, arrivals at rate lam, closes at T where lam*int_0^T F = N.
# Share of samples <= x: (int_0^x F + F(x)(T-x)) / int_0^T F. No fitted constants.
import json,math,collections,random,bisect,statistics as st
LAM=.56; S=.5   # arrivals per ms; grid step ms
def predict(v,N,q=.9):
    n=len(v); F=[];I=[];c=0;i=0
    while True:
        f=bisect.bisect_right(v,i*S)/n; c+=f*S; F.append(f); I.append(c)
        if LAM*c>=N: break
        i+=1
    T=i*S
    for j in range(i+1):
        if (I[j]+F[j]*(T-j*S))/I[i]>=q: return j*S,T
T=json.load(open('trace.json')); random.seed(1)
def lat(a):
    if a.get('Trace'): v=T[a['Trace']]; m=sum(v)/len(v); return sorted(x*80/m for x in v)
    s=a['Sigma']; return sorted(80*math.exp(s*random.gauss(0,1)-s*s/2) for _ in range(200000))
if __name__=='__main__':
    rows=[]
    for g in ['over0','over1','over2','over3','rep0','rep1','rep2','rep3','rep4']:
        d=collections.defaultdict(list)
        for l in open(f'scrape-{g}.raw'):
            p=l.split()
            if len(p)==6 and 35<float(p[0])<(330 if 'over' in g else 1e9) and float(p[5])>0: d[p[1]].append(float(p[5]))
        for a in json.load(open(f'arms-{g}.json')):
            k=a['Name'].split('_')[-1]
            if k=='off' or a['Name'].startswith('off') or k=='buf50': continue
            N=int(k[2:]) if k.startswith('rc') else 50
            v=lat(a); p,t=predict(v,N); rows.append((a['Name'],N,v[int(.9*len(v))],p,st.median(d[a['Name']]),t))
    print(f"{'arm':28s} {'N':>4s} {'true p90':>8s} {'formula':>8s} {'Envoy median':>12s} {'window ms':>9s}")
    for r in rows: print(f"{r[0]:28s} {r[1]:4d} {r[2]:8.0f} {r[3]:8.0f} {r[4]:12.0f} {r[5]:9.0f}")
    for nm,i in (('formula',3),('true p90',2)):
        e=[r[i]/r[4]-1 for r in rows]; print(f'{nm} vs Envoy: median abs error {100*st.median(map(abs,e)):.0f}%, range {100*min(e):+.0f}% to {100*max(e):+.0f}%')
