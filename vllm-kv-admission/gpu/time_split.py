"""Time split per setting, pauses, and Section 5.3 regrets with the full time model."""
import json, os, statistics as st, sys
import numpy as np
H=os.path.dirname(os.path.abspath(__file__))
fits={}
for d,n in (('.','Long'),('trace','Chat')):
    R=[r for r in map(json.loads,open(f'{H}/{d}/results.jsonl')) if r['phase']=='main' and r['mode']=='sync']
    A=np.array([[r['steps'],r['output_tokens'],r['scheduled_tokens']-r['output_tokens']] for r in R],float); y=np.array([r['engine_seconds'] for r in R])
    c=np.linalg.lstsq(A,y,rcond=None)[0]; fits[n]=c
    g=lambda s,k,f: st.mean(r[f] for r in R if r['setting']==s and r['slack']==k)
    for s,k in (('wm0.05','1x'),('full','1x'),('full','4x')):
        ds=g(s,k,'steps')-g('default',k,'steps'); dt=g(s,k,'scheduled_tokens')-g('default',k,'scheduled_tokens')
        print(n,s,k,f'steps {ds:+.0f} = {ds*c[0]:+.1f}s, tokens {dt:+.0f} = {dt*c[2]:+.1f}s, model {ds*c[0]+dt*c[2]:+.1f}s, measured {g(s,k,"engine_seconds")-g("default",k,"engine_seconds"):+.1f}s; p99 gap {1e3*g(s,k,"itl_p99"):.0f} ms; pause {g(s,k,"itl_max"):.2f}')
    for s in ('default','wm0.05'): print(n,s,'both caps: tok/s',round(st.mean(r['tok_per_s'] for r in R if r['setting']==s),1),'p99',round(1e3*st.mean(r['itl_p99'] for r in R if r['setting']==s)),'pause',round(st.mean(r['itl_max'] for r in R if r['setting']==s),2),'recomp',round(st.mean(r['recomputed_pct'] for r in R if r['setting']==s),1),'ttft',round(st.mean(r['ttft_mean'] for r in R if r['setting']==s),1))
    print(n,'prompt mean',(sum(r['needed_tokens']-r['output_tokens'] for r in R)/len(R))/128+1)
