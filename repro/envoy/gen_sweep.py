import re
src=open('gen.py').read().split("T=json.load(open('trace.json'))")[0]; exec(src)
T=json.load(open('trace.json')); L=[[300,.3],[300,.5],[300,.7],[300,.9]]
full={n:next(k for k in T if n in k) for n in('snPEbQbBcv','KraG_YzyRm','XkZlXZsTX8')}
for g,(n,k) in enumerate(full.items()): mk(f'sweep{g}',[(f'{n[:3]}_{q}',dict(Trace=k),q,L) for q in('off','docs','rc100','rc200','rc500')])
import formula
out=open('sweep_prediction.txt','w')
print('Written BEFORE the sweep ran. Predicted p90 read per window (ms); compare with per-window median of min_rtt.',file=out)
for n,k in full.items():
    v=formula.lat(dict(Trace=k))
    for q in(50,100,200,500):
        r=[]
        for ld in(.3,.5,.7,.9): formula.LAM=ld*.8; r.append(f'{formula.predict(v,q)[0]:6.1f}')
        print(f"{n[:3]} N={q:3d} loads .3 .5 .7 .9:",*r,f' true p90 {v[int(.9*len(v))]:.0f}',file=out)
