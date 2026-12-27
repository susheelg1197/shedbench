"""Section 5.3 with the full time model (step + output token + other token), fitted on each GPU round."""
import json, os, collections, statistics as st
H=os.path.dirname(os.path.abspath(__file__)); V=os.path.join(H,'..')
FITS={'Long fit':(15.78,1.021,0.156),'Chat fit':(15.38,1.205,0.287),'both':(17.76,0.583,0.415)}  # ms, from make_tables.py
g=collections.defaultdict(dict)
for x in json.load(open(V+'/cap_round.json')): g[x['workload'],x['rule']][x['seed']]=x
RULES=list(dict.fromkeys(k[1] for k in g)); MAX=[r for r in RULES if r.startswith('max')]; W=['conv','code','heavy','short','equal']
S={w:(range(5) if w!='equal' else [0]) for w in W}
def T(w,q,f,seeds):
    def one(x):
        o=x['tok_per_step']*x['steps']; return f[0]*x['steps']+f[1]*o+f[2]*(x['scheduled']-o)
    return st.mean(one(g[w,q][s]) for s in seeds)
for n,f in FITS.items():
    tuned=min(MAX,key=lambda m:T('conv',m,f,range(5,10))); print(f'\n{n}: tuned {tuned}')
    reg={}
    for w in W:
        t={q:T(w,q,f,S[w]) for q in RULES}; b=min(t.values()); reg[w]={q:100*(t[q]/b-1) for q in RULES}
        print(w,{q:round(reg[w][q],1) for q in ('default','wm0.02','wm0.05',tuned)},'best',min(t,key=t.get))
    print('worst of four',{q:round(max(reg[w][q] for w in W[:4]),1) for q in ('default','wm0.02','wm0.05',tuned)},'hindsight limit',min((round(max(reg[w][m] for w in W[:4]),1),m) for m in MAX))
