# Builds every result table of the draft directly from the raw result files, so no number is typed by hand.
import re,glob,collections,statistics as st
R='results/'
L=re.compile(r'^(\S+)\s+load ([\d.]+)\s+503\s+([\d.]+)%\s+timeouts\s+([\d.]+)%\s+served/capacity\s+([\d.]+)%\s+p50\s+(\d+)')
def rows(g):
    return [(m[1],float(m[2]),float(m[3]),float(m[4]),float(m[5]),int(m[6])) for l in open(f'{R}results-{g}.txt') if (m:=L.match(l))]
def tab(name,cols,head,body):
    open(f'tab_{name}.tex','w').write('\\begin{tabular}{'+cols+'}\\toprule\n'+head+'\\\\\\midrule\n'+'\\\\\n'.join(body)+'\\\\\\bottomrule\\end{tabular}\n')
N={'snP':'A','KLH':'B','Kra':'C','XkZ':'D','z83':'E','qZB':'F','VMy':'G','FME':'H','O5m':'I','z23':'J'}
f2=lambda x:f'{x:.2f}'; f1=lambda x:f'{x:.1f}'
out=[]
# 1 docs example, 19 services, first run and repeats
first={m[1].split('_',2)[2][:3]+'|'+m[1]:float(m[2]) for l in open('first-run/results.txt') if (m:=re.match(r'(MS_\S+)\s+requests \d+\s+503\s+([\d.]+)%',l))}
rep=collections.defaultdict(list); order={}
for i in range(5):
    for n,_,r,*_ in rows(f'rep{i}'):
        rep[n.split('_')[2][:3]].append(r) if re.search(r'_r\d$',n) else None
    for n,_,r,*_ in rows(f'order{i}'): order[n]=r
top=sorted(((v,k.split('|')[0]) for k,v in first.items() if v>1),reverse=True)
tab('docs','lrrrr','Service & First run & \\multicolumn{3}{c}{Repeats}',[f'{N[k]} & {f2(v)} & '+' & '.join(map(f2,rep[k])) for v,k in top])
rest=sorted((v for v in first.values() if v<=1),reverse=True)
out+=[f'19 services: {len(first)}; above 1%: {len(top)}; others: {rest}',f'always above 1%: {[N[k] for v,k in top if min(rep[k])>1]}','order '+str({k:v for k,v in order.items()})]
# 2 sample count and load
s={}
s=collections.defaultdict(list)
for r_ in('','r1'):
    for i in range(3):
        for n,l,r,*_ in rows(f'sweep{i}{r_}'): s[n.split('_')[0][:3],n.split('_')[1],l].append(r)
C=[('docs',50),('rc100',100),('rc200',200),('rc500',500)]
tab('sweep','lrrrrr','Service & $N$ & 30\\% & 50\\% & 70\\% & 90\\%',[f'{N[v]} & {n} & '+' & '.join(' / '.join(map(f2,s[v,c,l])) for l in(.3,.5,.7,.9)) for v in('snP','Kra','XkZ') for c,n in C])
# 3 probe size
p=collections.defaultdict(list)
for i in range(3):
    for r_ in('','r1','r2'):
        for n,l,r,*_ in rows(f'probe{i}{r_}'):
            a,b=n.split('_'); p[a,int(b[1:])].append(r)
tab('probe','rrrr','$m$ & A & C & G',[f'{m} & '+' & '.join(f'{st.mean(p[v,m]):.1f} ({min(p[v,m]):.1f}--{max(p[v,m]):.1f})' for v in('snP','Kra','VMy')) for m in(3,6,12,25,50)])
out.append('probe runs per cell '+str({len(v) for v in p.values()})); 
mx=[max(p[v,m][j] for v in('snP','Kra','VMy')) for m in(3,6,12,25,50) for j in range(3)]; out.append(f'lowest worst-service value in any run: {min(mx)}')
# 4 Envoy defaults
g=collections.defaultdict(list)
for q in[f'gw{i}' for i in range(6)]+[f'gwr{i}' for i in range(3)]:
    for n,l,r,*_ in rows(q): g[tuple(n.split('_'))].append(r)
pc={}
for l in open(R+'probe_cost.txt'):
    w=l.split()
    if len(w)==5 and w[1].isdigit(): pc[w[0],int(w[1]),int(w[2])]=float(w[4])
j=lambda v:' / '.join(map(f2,v))
tab('gw','lrrrr','Service & Calculated & Defaults & $\\ell=51$ & $\\ell=m=51$',[f'{N[v]} & {f2(pc[v,3,50])} & {j(g[v,"gw"])} & {j(g[v,"gwF"])} & {j(g[v,"gwFM"])}' for v in('qZB','VMy','z83','XkZ','snP','KLH','Kra')])
e=sorted(x/pc[v,3,50]-1 for v in('qZB','VMy','z83','XkZ','snP','KLH','Kra') for x in g[v,'gw']); out.append(f'calc vs measured: {[round(100*x,1) for x in e]}')
out.append('gwFMN max '+str(max(x for k,v in g.items() if k[1]=='gwFMN' for x in v))+'  gwFM max '+str(max(x for k,v in g.items() if k[1]=='gwFM' for x in v)))
# 5 overload
o=collections.defaultdict(list); to=[]
for i in range(3):
    for r_ in('','r1'):
        d=collections.defaultdict(list)
        for x in rows(f'gwover{i}{r_}'): d[x[0]].append(x)
        for n,x in d.items():
            assert [y[1] for y in x]==[.7,1.5,.7],n
            o[tuple(n.split('_'))].append((max(x[0][2],x[2][2]),x[1][4],x[1][3]))
K=[('off','Filter off'),('gw','Defaults'),('gwF','$\\ell=51$'),('gwFM','$\\ell=m=51$')]
tab('over','lrrrrrr','& \\multicolumn{3}{c}{Refused at 70\\% load (\\%)} & \\multicolumn{3}{c}{Useful work at 150\\% load (\\%)}\\\\ Setting & A & C & G & A & C & G',[t+' & '+' & '.join(j([y[0] for y in o[v,k]]) for v in('snP','Kra','VMy'))+' & '+' & '.join(' / '.join(f1(y[1]) for y in o[v,k]) for v in('snP','Kra','VMy')) for k,t in K])
out.append('timeouts off '+str(sorted(y[2] for k,v in o.items() if k[1]=='off' for y in v))+' with filter max '+str(max(y[2] for k,v in o.items() if k[1]!='off' for y in v)))
# 6 server size
z=collections.defaultdict(lambda:collections.defaultdict(list))
for r_ in('','r1'):
    for i in range(4):
        for n,l,r,t,u,q in rows(f'size{i}{r_}'): z[n][l].append((r,u,q))
out.append('size arms '+' '.join(sorted(z)))
def szrow(n,w,v,t): x=z[n]; h=lambda l,i,f:' / '.join(f(y[i]) for y in x[l]); return f'{w} & {N[v]} & {t} & {h(.7,0,f2)} & {h(.9,0,f2)} & {h(1.5,1,f1)} & {h(1.5,2,str)}'
b=[]
for w in(16,128):
    for v in('snP','Kra'):
        for n in sorted(z):
            m=re.match(rf'{v}{w}_(.+)$',n)
            if m:
                t=m[1]; q=re.match(r'rc500f(\d+)(?:m(\d+))?$',t)
                b.append(szrow(n,w,v,'50, 25, 50' if t=='docs' else f'500, {q[1]}, {q[2] or 50}') if t=='docs' or q else None)
tab('size','rlrrrrr','Workers & Service & $N$, $\\ell$, $m$ & 70\\% & 90\\% & Work & Median',[x for x in b if x])
open('numbers.txt','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
# 7 fixed limits
import math
o=collections.defaultdict(list)
for i in range(3):
    for r_ in('','r1'):
        d=collections.defaultdict(list)
        for x in rows(f'fixed{i}{r_}'): d[x[0]].append(x)
        for n,x in d.items():
            assert [y[1] for y in x]==[.7,.9,1.5,.7],n
            o[tuple(n.split('_'))].append((max(x[0][2],x[3][2]),x[1][2],x[2][4],x[2][5]))
K=[('gw','Defaults'),('adapt51','Adaptive, $\\ell=m=51$'),('fix51','Fixed at 51'),('fix64','Fixed at 64'),('fix80','Fixed at 80')]
rng=lambda v,f:(f(min(v))+'--'+f(max(v))) if f(min(v))!=f(max(v)) else f(v[0])
b=[]
for k,t in K:
    v=[y for s_ in('snP','Kra','VMy') for y in o[s_,k]]; assert len(v)==6
    b.append(f'{t} & '+' & '.join([rng([y[0] for y in v],f2),rng([y[1] for y in v],f2),rng([y[2] for y in v],f1),rng([y[3] for y in v],str)]))
tab('fixed','lrrrr','Limit & 70\\% load & 90\\% load & Work & Median',b)
print('\n'.join(b)); print({k:[tuple(y[:3]) for y in v] for k,v in o.items() if k[1] in('adapt51','fix80')})

# 8 wrong capacity
o=collections.defaultdict(list)
for i in range(6):
    d=collections.defaultdict(list)
    for x in rows(f'wrong{i}'): d[x[0]].append(x)
    for n,x in d.items():
        x=sorted(x[:],key=lambda y:y[1]); assert [y[1] for y in x]==[.7,.7,.9,1.5],n
        m=re.match(r'(snP|Kra|VMy)(\d+)_(.+)$',n); o[m[2],m[3]].append((max(x[0][2],x[1][2]),x[2][2],x[3][4],x[3][5]))
b=[]
for w in('128','32'):
    for k,t in K[1:]:
        v=o[w,k]; assert len(v)==3
        b.append(f'{w} & {t} & '+' & '.join([rng([y[0] for y in v],f2),rng([y[1] for y in v],f2),rng([y[2] for y in v],f1),rng([y[3] for y in v],str)]))
tab('wrong','rlrrrr','Workers & Limit & 70\\% load & 90\\% load & Work & Median',b); print('\n'.join(b))
