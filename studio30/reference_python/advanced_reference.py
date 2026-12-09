"""Independent SciPy SLSQP / HiGHS reference and exact Fraction certificate verifier.
No arbitrary evaluation of user source code. LP certificate reconstruction is attempted, never assumed.
"""
import math, json, sys
from fractions import Fraction as F
import numpy as np
from scipy.optimize import minimize, linprog

def expr(e,x):
    if isinstance(e,(int,float)): return float(e)
    op,*args=e
    if op=='x':return x[args[0]]
    a=[expr(v,x) for v in args]
    funcs={'add':lambda a,b:a+b,'sub':lambda a,b:a-b,'mul':lambda a,b:a*b,'div':lambda a,b:a/b,'pow':lambda a,b:a**b,'min':min,'max':max,'neg':lambda a:-a,'abs':abs,'sqrt':math.sqrt,'exp':math.exp,'log':math.log,'sin':math.sin,'cos':math.cos}
    return funcs[op](*a)

def nlp(m):
    """Independent local constrained search. No claim of global optimality."""
    bounds=np.asarray(m['bounds'],float); base=np.asarray(m['baseline'],float); objs=m['objectives']; w=np.array([o.get('weight',1) for o in objs]);w=w/w.sum()
    def raw(x):return np.array([expr(o['expr'],x) for o in objs])
    def z(x):return np.array([(v-o['lower'])/(o['upper']-o['lower']) if o['sense']=='max' else (o['upper']-v)/(o['upper']-o['lower']) for v,o in zip(raw(x),objs)])
    def u(x):return float(w@z(x))
    def ix(t):return bounds[:,0]+t*(bounds[:,1]-bounds[:,0])
    bz=z(base);cons=[{'type':'ineq','fun':lambda t:z(ix(t))},{'type':'ineq','fun':lambda t:1-z(ix(t))}]
    if m.get('nonDegradation'):cons.append({'type':'ineq','fun':lambda t:z(ix(t))-bz})
    for c in m.get('constraints',[]):
        sign=-1 if c['sense']=='le' else 1
        cons.append({'type':'eq' if c['sense']=='eq' else 'ineq','fun':lambda t,c=c,sign=sign:sign*(expr(c['expr'],ix(t))-c.get('rhs',0))/c.get('scale',1)})
    def violation(t):return max([0]+[float(np.max(np.abs(v))) if c['type']=='eq' else float(max(0,-np.min(v))) for c in cons for v in [np.atleast_1d(c['fun'](t))]])
    t0=(base-bounds[:,0])/(bounds[:,1]-bounds[:,0]);assert np.all((0<=t0)&(t0<=1)) and violation(t0)<=1e-7
    best=(u(base),base,False);rng=np.random.default_rng(813);runs=[]
    for t in [t0,*rng.random((15,len(t0)))]:
        try:
            sol=minimize(lambda t:-u(ix(t)),t,method='SLSQP',bounds=[(0,1)]*len(t),constraints=cons,options={'ftol':1e-13,'maxiter':2000})
            viol=violation(sol.x); val=u(ix(sol.x));runs.append({'success':bool(sol.success),'violation':viol,'value':val})
            if viol<=1e-7 and val>best[0]:best=(val,ix(sol.x),bool(sol.success))
        except (ValueError,OverflowError,ZeroDivisionError):continue
    return {'utility':best[0],'decision':best[1].tolist(),'objectives':raw(best[1]).tolist(),'local_solver_success':best[2],'runs':runs,'scope':'local numerical reference, not global proof'}

def verify(m):
    A=[[F(str(v)) for v in r] for r in m['A']];b,c,x,y=[[F(str(v)) for v in m[k]] for k in ['b','c','x','y']]
    dot=lambda a,b:sum((i*j for i,j in zip(a,b)),F(0))
    assert len(A)==len(b)==len(y) and len(c)==len(x) and all(len(r)==len(c) for r in A)
    p,d=dot(c,x),dot(b,y);pr=min(x)>=0 and all(dot(r,x)<=v for r,v in zip(A,b));du=min(y)>=0 and all(dot(r,y)>=v for r,v in zip(zip(*A),c))
    fmt=lambda a:f'{a.numerator}/{a.denominator}'
    return dict(primal_feasible=pr,dual_feasible=du,primal_value=fmt(p),dual_value=fmt(d),exact_gap=fmt(d-p),certified=pr and du and p==d)

def generate(m):
    """Solve primal and dual separately with HiGHS, reconstruct rational witnesses, verify exactly.
    A failed reconstruction does not imply the LP is nonoptimal; it remains uncertified."""
    A=np.array([[float(F(str(v))) for v in row] for row in m['A']]);b,c=[np.array([float(F(str(v))) for v in m[k]]) for k in ['b','c']]
    p=linprog(-c,A_ub=A,b_ub=b,method='highs');d=linprog(b,A_ub=-A.T,b_ub=-c,method='highs')
    out={'primal_solver_status':int(p.status),'dual_solver_status':int(d.status),'certified':False}
    if not(p.success and d.success):return out
    for den in [100,10000,1000000,100000000]:
        cert={**m,'mode':'certificate','x':[str(F(float(v)).limit_denominator(den)) for v in p.x],'y':[str(F(float(v)).limit_denominator(den)) for v in d.x]}
        r=verify(cert);out.update(r);out['witness']=cert
        if r['certified']:break
    return out

if __name__=='__main__':
    m=json.load(open(sys.argv[1])); r=nlp(m) if m['mode']=='nlp' else generate(m);print(json.dumps(r,indent=2))
