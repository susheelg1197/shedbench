src=open('gen.py').read().split("T=json.load(open('trace.json'))")[0]
src=src.replace("        if kind=='off'","        if 'f50' in kind: f['gradient_controller_config']['concurrency_limit_params']['min_concurrency_limit']=50; kind=kind.replace('f50','')\n        if kind=='off'"); assert 'f50' in src; exec(src)
T=json.load(open('trace.json')); k=next(x for x in T if 'KraG_YzyRm' in x); s2=next(x for x in T if 'snPEbQbBcv' in x); H=[[900,.9],[210,1.5]]
for g,(n,t) in enumerate([('Kra1',k),('Kra2',k),('Kra3',k),('snP1',s2)]): mk(f'floor{g}',[(f'{n}_{q}',dict(Trace=t),q,H) for q in('off','docs','rc500','rc200f50','rc500f50')])
