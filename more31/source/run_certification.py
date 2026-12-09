from pathlib import Path
from fractions import Fraction as F
import sys,json,itertools,copy,subprocess
import numpy as np
from scipy.optimize import linprog,milp,Bounds,LinearConstraint,minimize
from certify import verify,reduced,lp
P=Path(__file__).resolve().parents[1];O=P/'results'; C=O/'certificates';C.mkdir(exist_ok=True)
rng=np.random.default_rng(3109); calls=0; n_farkas=0; n_opt=0

def fl(a):return np.array(a,dtype=float) if not any('/' in str(v) for v in np.array(a).flat) else np.array([float(F(str(v))) for v in np.array(a).flat]).reshape(np.shape(a))
def rats(x):return [str(F(float(v)).limit_denominator(10**6)) for v in x]
def write(name,obj): (O/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def lpgen(m):
    global calls,n_farkas,n_opt
    A,b,c=map(fl,(m['A'],m['b'],m['c']));p=linprog(-c,A_ub=A,b_ub=b,bounds=(0,None),method='highs');calls+=1
    if p.status==2:
        # y>=0, A^T y>=0, b^T y<=-1
        f=linprog(np.ones(len(b)),A_ub=np.vstack([-A.T,b]),b_ub=np.r_[np.zeros(len(c)),-1],bounds=(0,None),method='highs');calls+=1
        if not f.success:raise RuntimeError('Farkas witness failed')
        w={'status':'infeasible','y':rats(f.x)};n_farkas+=1
    elif p.success:
        d=linprog(b,A_ub=-A.T,b_ub=-c,bounds=(0,None),method='highs');calls+=1
        if not d.success:raise RuntimeError('dual failed')
        w={'status':'optimal','x':rats(p.x),'y':rats(d.x)};n_opt+=1
    else:raise RuntimeError(str(p.message))
    lp(m,w);return w

def model(k,case):
    # Two scenarios, two activities per scenario; t guarantees common robust utility.
    # x=(p0,q0,p1,q1,t), z binary first-stage actions. Non-financial shared resource caps.
    A=[];D=[];b=[]
    def add(a,d,r):A.append(a);D.append(d);b.append(int(r))
    for s in range(2):
        for j in range(2):
            a=[0]*5;a[2*s+j]=1;add(a,[-int(v) for v in rng.integers(0,4,k)],rng.integers(2,7))
        a=[0]*5;a[2*s]=1;a[2*s+1]=2;add(a,[0]*k,10+s)
        a=[0]*5;a[2*s]=-2;a[2*s+1]=-3;a[4]=1;add(a,[0]*k,0)
        # Minimum output in each scenario; some binary assignments infeasible.
        a=[0]*5;a[2*s]=-1;a[2*s+1]=-1;add(a,[0]*k, -int(rng.integers(2,5)))
    add([0]*5,[int(v) for v in rng.integers(1,4,k)],3 if case%2==0 else 5)
    add([0]*5,[int(v) for v in rng.integers(1,4,k)],4)
    return {'A':A,'D':D,'b':b,'c':[0,0,0,0,1],'e':[-1]*k}

def milp_run(m,i):
    leaves=[]
    for z in itertools.product([0,1],repeat=len(m['e'])):
        sub,_=reduced(m,z);leaves.append({'z':list(z),'witness':lpgen(sub)})
    rec={'kind':'milp','model':m,'certificate':{'leaves':leaves}};v=verify(rec)
    A=np.column_stack([m['A'],m['D']]);c=np.r_[m['c'],m['e']];k=len(m['e']);n=len(m['c'])
    r=milp(-c,integrality=np.r_[np.zeros(n),np.ones(k)],bounds=Bounds(np.zeros(n+k),np.r_[np.full(n,np.inf),np.ones(k)]),constraints=LinearConstraint(A,-np.inf,m['b']))
    if v['status']=='certified_infeasible':assert r.status==2
    else:assert r.success and abs(-r.fun-float(F(v['value'])))<1e-7
    (C/f'milp_{i:02}.json').write_text(json.dumps(rec,indent=2)+'\n');return {'id':i,**v,'highs':None if not r.success else -float(r.fun)}

def qp_run(i):
    # Constructed rational KKT truth; independently solve numerical QP, verify exact truth.
    n=3;R=rng.integers(-3,4,(4,n)); x=rng.integers(0,5,n);x[0]=0 if i%2==0 else 2
    y=np.array([2,0,1]); A=rng.integers(-2,4,(3,n)); b=A@x+np.array([0,3,0]);z=np.where(x==0,1,0);d=rng.integers(-2,5,4);q=z-A.T@y-R.T@(R@x-d)
    m={k:v.tolist() for k,v in {'R':R,'d':d,'q':q,'A':A,'b':b}.items()};w={k:v.tolist() for k,v in {'x':x,'y':y,'z':z}.items()}; rec={'kind':'qp','model':m,'certificate':w};v=verify(rec)
    f=lambda t: .5*np.sum((R@t-d)**2)+q@t; jac=lambda t:R.T@(R@t-d)+q
    r=minimize(f,np.ones(n),jac=jac,bounds=Bounds(np.zeros(n),np.full(n,np.inf)),constraints=LinearConstraint(A,-np.inf,b),method='SLSQP',options={'ftol':1e-10,'maxiter':1000})
    err=abs(r.fun-float(F(v['value'])));assert err<1e-6 and np.max(A@r.x-b)<1e-6 and min(r.x)>=-1e-6
    (C/f'qp_{i:02}.json').write_text(json.dumps(rec,indent=2)+'\n');return {'id':i,**v,'slsqp':float(r.fun),'slsqp_success':bool(r.success),'difference':float(err)}

ms=[milp_run(model(3+i%2,i),i) for i in range(24)]
qs=[qp_run(i) for i in range(24)]
# Additional explicit all-infeasible MILP.
m=model(3,24);m['A'].append([0]*5);m['D'].append([0]*3);m['b'].append(-1);ms.append(milp_run(m,24))
# Tampering: missing leaf, forged Farkas, forged primal, invalid quadratic KKT.
bad=[]
r=json.loads((C/'milp_00.json').read_text());t=copy.deepcopy(r);t['certificate']['leaves'].pop();bad.append(t)
t=copy.deepcopy(r);next(l for l in t['certificate']['leaves'] if l['witness']['status']=='infeasible')['witness']['y']=['0']*len(r['model']['b']);bad.append(t)
t=copy.deepcopy(r);next(l for l in t['certificate']['leaves'] if l['witness']['status']=='optimal')['witness']['x'][0]='999';bad.append(t)
t=json.loads((C/'qp_00.json').read_text());t['certificate']['z'][0]+=1;bad.append(t)
rejected=0
for t in bad:
    try:verify(t)
    except ValueError:rejected+=1
assert rejected==len(bad)
# Check exact LP witnesses using original native and JS verifiers as well (12 leaves of each type? native optimal only).
base=Path(sys.argv[1]) if len(sys.argv)>1 else None; native=0
if base:
    for f in sorted(C.glob('milp_*.json'))[:3]:
        r=json.loads(f.read_text())
        for leaf in r['certificate']['leaves']:
            w=leaf['witness']
            if w['status']!='optimal':continue
            sub,_=reduced(r['model'],leaf['z']); mm={'mode':'certificate',**sub,'x':w['x'],'y':w['y']}; pp=O/'_native_witness.json';pp.write_text(json.dumps(mm))
            for cmd in [[str(base/'bin/more-linux-amd64'),str(pp)],['node',str(base/'source/cli.js'),str(pp)]]:
                rr=json.loads(subprocess.check_output(cmd,text=True));assert rr['certified'];native+=1
    (O/'_native_witness.json').unlink(missing_ok=True)
summary={'milp_instances':len(ms),'milp_certified_optimal':sum(x['status']=='certified_optimal' for x in ms),'milp_certified_infeasible':sum(x['status']=='certified_infeasible' for x in ms),'binary_leaves':sum(x['leaves'] for x in ms),'lp_optimal_certificates':n_opt,'farkas_certificates':n_farkas,'highs_lp_calls':calls,'highs_milp_calls':len(ms),'convex_qp_certificates':len(qs),'qp_slsqp_success':sum(x['slsqp_success'] for x in qs),'qp_max_abs_difference':max(x['difference'] for x in qs),'tampered_certificates_rejected':rejected,'v30_native_exact_lp_checks':native,'milp':ms,'qp':qs}
write('certification.json',summary);print(json.dumps({k:v for k,v in summary.items() if k not in ['milp','qp']},indent=2))
