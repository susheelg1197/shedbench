src=open('gen.py').read().split("T=json.load(open('trace.json'))")[0]
src=src.replace("        if kind=='off'","        if 'f50' in kind: f['gradient_controller_config']['concurrency_limit_params']['min_concurrency_limit']=50; kind=kind.replace('f50','')\n        if kind=='off'"); assert 'f50' in src; exec(src)
T=json.load(open('trace.json')); k=next(x for x in T if 'KraG_YzyRm' in x); s2=next(x for x in T if 'snPEbQbBcv' in x); H=[[900,.9],[210,1.5]]
mk('floor4',[(f'{n}_docsf50',dict(Trace=t),'docsf50',H) for n,t in(('KraA',k),('KraB',k),('KraC',k),('snPA',s2),('snPB',s2))])
