# Probe-size sweep: docs example (p90, N=50, minimum limit 25) with min_concurrency m varied. Original order, 64 workers, 70% load.
import json
src=open('gen_gw.py').read().split("for i in range(6)")[0]; exec(src)
services=[pick(x) for x in('snPEbQbBcv','KraG_YzyRm','VMyh749EU9')]
arms=[(k.split('/')[1][:3]+f'_p{m}',k,{'m':m,'f':25}) for m in(3,6,12,25,50) for k in services]
for i in range(3): mk(f'probe{i}',arms[i::3],930)
for i in range(3):
    p=f'envoy-probe{i}.json'; s=open(p).read().replace('"sample_aggregate_percentile": {"value": 50}','"sample_aggregate_percentile": {"value": 90}'); assert s.count('"value": 90')==5; open(p,'w').write(s)
