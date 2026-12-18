# Guide settings with two values changed: min_concurrency 400, request_count 2000. 500 workers. FME and C together; KLH alone with an overload phase.
src=open('gen_gw.py').read().split("for i in range(6)")[0]; exec(src)
for g,xs,P in(('ali3',('FME9Tstnuy','KraG_YzyRm'),[[330,.7],[600,.7]]),('ali4',('KLH0K5XWXZ',),[[330,.7],[300,.7],[210,1.5]])):
    arms=[((k:=pick(x)).split('/')[1][:3]+'500_fix',k,{}) for x in xs]; mk(g,arms,1); A=json.load(open(f'arms-{g}.json'))
    for y in A: y['Workers']=500; y['Phases']=P
    json.dump(A,open(f'arms-{g}.json','w')); E=json.load(open(f'envoy-{g}.json'))
    for l in E['static_resources']['listeners']:
        c=l['filter_chains'][0]['filters'][0]['typed_config']['http_filters'][0]['typed_config']['gradient_controller_config']
        c['sample_aggregate_percentile']={'value':60}; c['concurrency_limit_params']={'max_concurrency_limit':500,'concurrency_update_interval':'15s'}
        c['min_rtt_calc_params']={'jitter':{'value':15},'interval':'60s','request_count':2000,'min_concurrency':400,'buffer':{'value':25}}
    json.dump(E,open(f'envoy-{g}.json','w')); print(g,[(a['Name'],a['Workers']) for a in A],json.dumps(c['min_rtt_calc_params']))
