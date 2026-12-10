"""Research CLI: exact verification, LP/bounded MILP certification and convex QP candidates."""
import argparse,json,sys,itertools
from pathlib import Path
from exact import verify,reduced
from replay import lpgen,fl,rats
import numpy as np
from scipy.optimize import minimize,Bounds,LinearConstraint
from scipy.sparse import csc_matrix

def solve_qp(m,backend):
    R,d,q,A,b=map(fl,(m['R'],m['d'],m['q'],m['A'],m['b']));n=len(q)
    A=A.reshape(-1,n);R=R.reshape(-1,n)
    fun=lambda t:float(.5*np.sum((R@t-d)**2)+q@t)
    jac=lambda t:R.T@(R@t-d)+q
    if backend=='osqp':
        import osqp
        solver=osqp.OSQP();solver.setup(P=csc_matrix(R.T@R),q=q-R.T@d,A=csc_matrix(np.vstack([A,np.eye(n)])),l=np.r_[np.full(len(b),-np.inf),np.zeros(n)],u=np.r_[b,np.full(n,np.inf)],verbose=False,adaptive_rho=False,polishing=True,eps_abs=1e-9,eps_rel=1e-9,max_iter=100000)
        r=solver.solve();x=r.x; success=r.info.status_val==1;status=r.info.status
        y=np.maximum(r.y[:len(b)],0);z=np.maximum(-r.y[len(b):],0)
    else:
        r=minimize(fun,np.ones(n),jac=jac,bounds=Bounds(np.zeros(n),np.full(n,np.inf)),constraints=LinearConstraint(A,-np.inf,b),method='SLSQP',options={'ftol':1e-10,'maxiter':1000});x=r.x;success=r.success;status=str(r.message);y=np.maximum(r.multipliers[:len(b)],0);z=np.maximum(jac(x)+A.T@y,0)
    if not success or x is None or not np.all(np.isfinite(x)):raise ValueError('QP solver did not converge: '+status)
    violation=max(0.,float(np.max(A@x-b,initial=0)),float(-np.min(x)))
    if violation>1e-7:raise ValueError('QP feasibility tolerance exceeded')
    candidate={'kind':'qp','model':m,'certificate':{'x':rats(x),'y':rats(y),'z':rats(z)}}
    result={'status':'numerical_candidate','backend':backend,'objective':fun(x),'max_violation':violation,'x':x.tolist()}
    try:result.update(verify(candidate));result['record']=candidate
    except ValueError as e:result['certificate_failure']=str(e)
    return result

def solve(doc,backend):
    kind=doc['kind'];m=doc['model']
    if kind=='lp':w=lpgen(m)
    elif kind=='milp':
        k=len(m['e']);
        if k>12:raise ValueError('maximum 12 binary variables')
        w={'leaves':[{'z':list(z),'witness':lpgen(reduced(m,z)[0])} for z in itertools.product([0,1],repeat=k)]}
    elif kind=='qp':return solve_qp(m,backend)
    else:raise ValueError('unsupported problem kind')
    rec={'kind':kind,'model':m,'certificate':w};return {**verify(rec),'record':rec}

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['solve','verify']);p.add_argument('--input',type=Path,required=True);p.add_argument('--backend',choices=['slsqp','osqp'],default='slsqp');p.add_argument('--certify',action='store_true');p.add_argument('--output',type=Path);a=p.parse_args()
    try:
        doc=json.loads(a.input.read_text());r=verify(doc) if a.action=='verify' else solve(doc,a.backend);out=json.dumps(r,indent=2,allow_nan=False)+'\n';print(out,end='');
        if a.output:a.output.write_text(out)
        return 0 if not a.certify or r['status'].startswith('certified_') else 2
    except (ValueError,KeyError,TypeError,ImportError,RuntimeError,IndexError,AttributeError) as e:print(json.dumps({'status':'error','detail':str(e)}),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
