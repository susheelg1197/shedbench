# All 19 services, docs example with only the buffer changed (50% and 10%; docs = 25%). Rotated so that a service gets a new slot.
src=open('gen_order.py').read().split("T=json.load")[0].replace("'([fm])","'(?<!u)([fm])").replace("'[fm]","'(?<!u)[fm]"); exec(src)
T=json.load(open('trace.json')); ks=list(T)
for b,off in((50,0),(10,3)):
    a=[(f"b{b}_"+k.replace('/','_'),dict(Trace=k),f'buf{b}',[[930,.7]]) for k in ks]+[(f'b{b}_off',dict(Trace='MS_51052/snPEbQbBcv'),'off',[[930,.7]])]; a=a[off:]+a[:off]
    for i in range(4): mk(f'buf{b}_{i}',a[i::4])
