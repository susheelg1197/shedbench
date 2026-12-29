"""The fixed point q / E[1 - g] at tolerance 1 for the settings of DRIFT-NOISE-PREDICTIONS.md, and two rows of the preprint's table as a check. Needs numpy."""
import numpy as np
r=np.random.default_rng(1)
def inv(sig,n,N=60000):
    out=[]
    for _ in range(N//2000): out.append(np.exp(sig*r.standard_normal((2000,n))-sig*sig/2).mean(1))
    s=np.concatenate(out); L=s.mean(); return 1/np.mean(1-np.minimum(1,L/s))
for name,sig,n,q,m in [("N1/4/5",1,800,4,"240,240,245"),("N2",1,800,8,509),("N3",1,1600,4,332),("N6",.5,800,4,595),("table n300",1,300,4,147),("table n300 .5",.5,300,4,339)]:
    print(name,round(q*inv(sig,n)),"simulated",m)
