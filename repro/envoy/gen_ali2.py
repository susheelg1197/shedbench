# Alibaba Cloud guide settings (guide page updated Aug 27, 2026) on a 500-worker server. 330 s (start) then 600 s, 70% load. Two arms per group (about 8,750 requests/s).
src=open('gen_gw.py').read().split("for i in range(6)")[0]; exec(src)
G=[None,None,('KLH0K5XWXZ','XkZlXZsTX8')]
for i,g in enumerate(G):
    if not g: continue
    n500=i==1; arms=[]
    for j,x in enumerate(g): k=pick(x); arms.append((k.split('/')[1][:3]+'500_'+('n500' if n500 and j==1 else 'ali'),k,{}))
    mk(f'ali{i}',arms,1); A=json.load(open(f'arms-ali{i}.json'))
    for y in A: y['Workers']=500; y['Phases']=[[330,.7],[600,.7]]
    json.dump(A,open(f'arms-ali{i}.json','w')); E=json.load(open(f'envoy-ali{i}.json'))
    for l in E['static_resources']['listeners']:
        c=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']
        c['sample_aggregate_percentile']={'value':60}; c['concurrency_limit_params']={'max_concurrency_limit':500,'concurrency_update_interval':'15s'}
        c['min_rtt_calc_params']={'jitter':{'value':15},'interval':'60s','request_count':500 if l['name'].endswith('n500') else 100,'min_concurrency':50,'buffer':{'value':25}}
        print(l['name'],json.dumps(c))
    json.dump(E,open(f'envoy-ali{i}.json','w'))
