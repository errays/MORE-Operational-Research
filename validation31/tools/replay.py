"""Reimplementation of archived run_certification.py generator at da5abf5; no archived data overwritten."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
import numpy as np
from scipy.optimize import linprog,milp,Bounds,LinearConstraint,minimize
from fractions import Fraction as F
from exact import verify,reduced,lp
import itertools,json,hashlib,time,argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

def fl(a):return np.array(a,dtype=float) if not any('/' in str(v) for v in np.array(a).flat) else np.array([float(F(str(v))) for v in np.array(a).flat]).reshape(np.shape(a))
def rats(x):return [str(F(float(v)).limit_denominator(10**6)) for v in x]
def lpgen(m):
    A,b,c=map(fl,(m['A'],m['b'],m['c']));p=linprog(-c,A_ub=A,b_ub=b,bounds=(0,None),method='highs')
    if p.status==2:
        f=linprog(np.ones(len(b)),A_ub=np.vstack([-A.T,b]),b_ub=np.r_[np.zeros(len(c)),-1],bounds=(0,None),method='highs')
        if not f.success:raise RuntimeError('Farkas witness failed')
        w={'status':'infeasible','y':rats(f.x)}
    elif p.success:
        d=linprog(b,A_ub=-A.T,b_ub=-c,bounds=(0,None),method='highs')
        if not d.success:raise RuntimeError('dual failed')
        w={'status':'optimal','x':rats(p.x),'y':rats(d.x)}
    else:raise RuntimeError(str(p.message))
    lp(m,w);return w

def model(rng,k,case):
    A=[];D=[];b=[]
    def add(a,d,r):A.append(a);D.append(d);b.append(int(r))
    for s in range(2):
        for j in range(2):
            a=[0]*5;a[2*s+j]=1;add(a,[-int(v) for v in rng.integers(0,4,k)],rng.integers(2,7))
        a=[0]*5;a[2*s]=1;a[2*s+1]=2;add(a,[0]*k,10+s)
        a=[0]*5;a[2*s]=-2;a[2*s+1]=-3;a[4]=1;add(a,[0]*k,0)
        a=[0]*5;a[2*s]=-1;a[2*s+1]=-1;add(a,[0]*k,-int(rng.integers(2,5)))
    add([0]*5,[int(v) for v in rng.integers(1,4,k)],3 if case%2==0 else 5)
    add([0]*5,[int(v) for v in rng.integers(1,4,k)],4)
    return {'A':A,'D':D,'b':b,'c':[0,0,0,0,1],'e':[-1]*k}

def qp_model(rng,i):
    n=3;R=rng.integers(-3,4,(4,n));x=rng.integers(0,5,n);x[0]=0 if i%2==0 else 2
    y=np.array([2,0,1]);A=rng.integers(-2,4,(3,n));b=A@x+np.array([0,3,0]);z=np.where(x==0,1,0);d=rng.integers(-2,5,4);q=z-A.T@y-R.T@(R@x-d)
    m={k:v.tolist() for k,v in {'R':R,'d':d,'q':q,'A':A,'b':b}.items()};w={k:v.tolist() for k,v in {'x':x,'y':y,'z':z}.items()};return m,w

def tasks():
    rng=np.random.default_rng(3109)
    t=[('milp',i,model(rng,3+i%2,i),None) for i in range(24)]
    for i in range(24):
        m,w=qp_model(rng,i);t.append(('qp',i,m,w))
    m=model(rng,3,24);m['A'].append([0]*5);m['D'].append([0]*3);m['b'].append(-1);t.append(('milp',24,m,None));return t

def solve_task(t):
    kind,i,m,w=t;start=time.perf_counter()
    if kind=='milp':
        leaves=[]
        for z in itertools.product([0,1],repeat=len(m['e'])):
            sub,_=reduced(m,z);leaves.append({'z':list(z),'witness':lpgen(sub)})
        w={'leaves':leaves};rec={'kind':kind,'model':m,'certificate':w};v=verify(rec)
        A=np.column_stack([m['A'],m['D']]);c=np.r_[m['c'],m['e']];k=len(m['e']);n=len(m['c']);r=milp(-c,integrality=np.r_[np.zeros(n),np.ones(k)],bounds=Bounds(np.zeros(n+k),np.r_[np.full(n,np.inf),np.ones(k)]),constraints=LinearConstraint(A,-np.inf,m['b']))
        if v['status']=='certified_infeasible':
            if r.status!=2:raise ValueError('HiGHS disagrees')
        elif not r.success or abs(-r.fun-float(F(v['value'])))>=1e-7:raise ValueError('HiGHS disagrees')
        diag={'highs_status':int(r.status),'leaves':len(leaves),'infeasible_leaves':sum(x['witness']['status']=='infeasible' for x in leaves)}
    else:
        rec={'kind':kind,'model':m,'certificate':w};v=verify(rec);R,d,q,A,b=map(np.array,(m['R'],m['d'],m['q'],m['A'],m['b']));n=len(q)
        fun=lambda t:.5*np.sum((R@t-d)**2)+q@t;jac=lambda t:R.T@(R@t-d)+q
        r=minimize(fun,np.ones(n),jac=jac,bounds=Bounds(np.zeros(n),np.full(n,np.inf)),constraints=LinearConstraint(A,-np.inf,b),method='SLSQP',options={'ftol':1e-10,'maxiter':1000})
        err=abs(r.fun-float(F(v['value'])));viol=max(0,float(np.max(A@r.x-b)),float(-min(r.x)))
        if err>=1e-6 or viol>=1e-6:raise ValueError('SLSQP disagrees')
        diag={'slsqp_success':bool(r.success),'slsqp_abs_error':float(err),'slsqp_violation':viol}
    return f'{kind}_{i:02}.json',rec,v,diag,time.perf_counter()-start

def main():
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=1);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True); start=time.perf_counter();t=tasks()
    if a.workers==1:res=list(map(solve_task,t))
    else:
        with ProcessPoolExecutor(max_workers=a.workers,mp_context=get_context('spawn')) as ex:res=list(ex.map(solve_task,t))
    hashes=json.loads((Path(__file__).resolve().parents[1]/'evidence/historical_hashes.json').read_text()); rows=[]
    for name,rec,v,d,elapsed in sorted(res):
        data=(json.dumps(rec,indent=2)+'\n').encode();(a.output/name).write_bytes(data);h=hashlib.sha256(data).hexdigest();rows.append({'file':name,'sha256':h,'hash_match':h==hashes[name],**v,**d,'seconds':elapsed})
    report={'workers':a.workers,'wall_seconds':time.perf_counter()-start,'verified':len(rows),'historical_sha_matches':sum(x['hash_match'] for x in rows),'rows':rows};(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='rows'});return 0 if all(x['hash_match'] for x in rows) else 1
if __name__=='__main__':raise SystemExit(main())
