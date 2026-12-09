"""Independent exact certificate verifier. Standard library only. No optimization solver."""
from fractions import Fraction as F
from itertools import product
import json,sys

def vec(a): return [F(str(x)) for x in a]
def mat(a): return [vec(r) for r in a]
def dot(a,b):
    if len(a)!=len(b): raise ValueError('dimension mismatch')
    return sum((x*y for x,y in zip(a,b)),F(0))
def require(v,msg):
    if not v: raise ValueError(msg)
def lp(m,w):
    A,b,c=mat(m['A']),vec(m['b']),vec(m['c']); n=len(c)
    require(len(A)==len(b) and all(len(r)==n for r in A),'invalid LP dimensions')
    y=vec(w['y']); require(len(y)==len(b) and all(v>=0 for v in y),'dual sign/dimension')
    at=[dot([r[j] for r in A],y) for j in range(n)]
    if w['status']=='infeasible':
        require(all(v>=0 for v in at) and dot(b,y)<0,'invalid Farkas certificate')
        return None
    require(w['status']=='optimal','unsupported LP witness status')
    x=vec(w['x']); require(len(x)==n and all(v>=0 for v in x),'primal sign/dimension')
    require(all(dot(r,x)<=v for r,v in zip(A,b)),'primal violation')
    require(all(v>=k for v,k in zip(at,c)),'dual violation')
    val=dot(c,x); require(val==dot(b,y),'nonzero duality gap');return val

def reduced(m,z):
    A,D,b,c,e=mat(m['A']),mat(m['D']),vec(m['b']),vec(m['c']),vec(m['e']); z=vec(z)
    require(len(A)==len(D)==len(b) and all(len(r)==len(c) for r in A) and all(len(r)==len(e) for r in D),'MILP dimensions')
    return {'A':[[str(v) for v in r] for r in A],'b':[str(v-dot(r,z)) for v,r in zip(b,D)],'c':[str(v) for v in c]},dot(e,z)

def milp(m,w):
    k=len(m['e']); require(k<=12,'binary count limit'); expected=set(product([0,1],repeat=k)); seen=set(); values=[]
    for leaf in w['leaves']:
        z=tuple(leaf['z']);require(z in expected and z not in seen,'duplicate or invalid leaf');seen.add(z)
        sub,constant=reduced(m,z);v=lp(sub,leaf['witness'])
        if v is not None: values.append((v+constant,z))
    require(seen==expected,'incomplete binary partition')
    if not values: return {'status':'certified_infeasible','leaves':len(seen)}
    val,z=max(values);return {'status':'certified_optimal','value':str(val),'binary':list(z),'leaves':len(seen),'feasible_leaves':len(values)}

def qp(m,w):
    # min 1/2 ||Rx-d||^2 + q'x, Ax<=b, x>=0. R is a constructive PSD factor.
    R,d,q,A,b=mat(m['R']),vec(m['d']),vec(m['q']),mat(m['A']),vec(m['b']);n=len(q)
    require(len(R)==len(d) and len(A)==len(b) and all(len(r)==n for r in R+A),'QP dimensions')
    x,y,z=map(vec,(w['x'],w['y'],w['z']));require(len(x)==len(z)==n and len(y)==len(b),'QP witness dimensions')
    require(all(v>=0 for v in x+y+z),'QP sign violation')
    slack=[v-dot(r,x) for r,v in zip(A,b)];require(all(v>=0 for v in slack),'QP primal violation')
    rr=[dot(r,x)-v for r,v in zip(R,d)]
    grad=[dot([r[j] for r in R],rr)+q[j] for j in range(n)]
    require(all(grad[j]+dot([r[j] for r in A],y)-z[j]==0 for j in range(n)),'QP stationarity')
    require(all(a*b==0 for a,b in zip(y,slack)) and all(a*b==0 for a,b in zip(z,x)),'QP complementarity')
    return {'status':'certified_global_optimum','value':str(dot(rr,rr)/2+dot(q,x))}

def verify(record):
    if record['kind']=='milp':return milp(record['model'],record['certificate'])
    if record['kind']=='qp':return qp(record['model'],record['certificate'])
    if record['kind']=='lp':
        v=lp(record['model'],record['certificate']);return {'status':'certified_infeasible' if v is None else 'certified_optimal','value':None if v is None else str(v)}
    raise ValueError('unknown certificate kind')
if __name__=='__main__':
    r=json.load(open(sys.argv[1]));print(json.dumps(verify(r),indent=2))
