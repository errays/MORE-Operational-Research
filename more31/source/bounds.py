"""Solver-independent conservative MORE intervals from certified value bounds.
Inputs must be rigorous bounds on the same objective/reference; incumbent alone is not proof.
All arithmetic is rational; no silent clipping of inconsistent bounds.
"""
from fractions import Fraction as F
import json,sys

def rational(x):return F(str(x))
def intervals(q,lower_anchor,v0,v1,v2):
    q,L=map(rational,[q,lower_anchor]); v0,v1,v2=[list(map(rational,v)) for v in [v0,v1,v2]]
    if L>q or any(a>b for a,b in [v0,v1,v2]):raise ValueError('invalid bounds/anchor')
    # Intersect with baseline admissibility and nested potential information.
    lo=[max(q,v0[0]),v1[0],v2[0]]; hi=[v0[1],v1[1],v2[1]]
    for i in range(1,3):lo[i]=max(lo[i],lo[i-1])
    for i in (1,0):hi[i]=min(hi[i],hi[i+1])
    if any(a>b for a,b in zip(lo,hi)):raise ValueError('inconsistent bounds and nesting')
    diff=lambda j,i:[max(F(0),lo[j]-hi[i]),hi[j]-lo[i]]
    ratio=None if lo[0]<=L else [(q-L)/(hi[0]-L),(q-L)/(lo[0]-L)]
    r01=diff(1,0);r02=diff(2,0)
    rci=None if r02[0]<=0 else [r01[0]/r02[1],min(F(1),r01[1]/r02[0])]
    d={'MOEI':ratio,'internal_gain':[lo[0]-q,hi[0]-q],'recovered_gain':r01,'residual_gain':diff(2,1),'total_gain':[lo[2]-q,hi[2]-q],'RCI':rci,'potential_intervals':list(zip(lo,hi))}
    return d

def serial(v):
    if isinstance(v,F):return str(v)
    if isinstance(v,dict):return {k:serial(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [serial(x) for x in v]
    return v
if __name__=='__main__':
    m=json.load(open(sys.argv[1]));print(json.dumps(serial(intervals(**m)),indent=2))
