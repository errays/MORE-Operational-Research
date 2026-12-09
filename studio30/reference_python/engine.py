"""MORE 2.5: resource vector, LP/MILP, finite scenarios.
Run: python engine.py examples/01_rh.json --out results/01_rh.json
"""
import argparse, json, itertools
from decimal import Decimal
from pathlib import Path
import numpy as np
from scipy.optimize import linprog, milp, Bounds, LinearConstraint
TOL=1e-8

def solve(model):
    n=len(model['variables']); actions=model.get('actions',[]); m=len(actions)
    if not 1<=n<=100 or m>10: raise ValueError('1–100 variables, 0–10 actions')
    if len(set(model['variables']))!=n: raise ValueError('duplicate variables')
    types=model.get("types",["continuous"]*n)
    if len(types)!=n or any(t not in ("continuous","integer","binary") for t in types): raise ValueError("invalid variable types")
    integer=np.array([t!="continuous" for t in types],dtype=int)
    ub=np.array([1. if t=="binary" else np.inf for t in types])
    def arr(x,shape):
        v=np.array(x,dtype=float)
        if v.shape!=shape or not np.isfinite(v).all(): raise ValueError(f'expected finite shape {shape}')
        return v
    A=arr(model.get('A',[]),(len(model.get('A',[])),n)) if model.get('A') else np.empty((0,n)); h=len(A)
    x0=arr(model['baseline'],(n,)); objs=model['objectives']; resources=model.get('resources',[]); p=len(resources)
    if not objs or len(objs)>16 or len({r['name'] for r in resources})!=p: raise ValueError('objectives/resources invalid')
    names=[r['name'] for r in resources]
    w=arr([o.get('weight',1) for o in objs],(len(objs),)); w=w/w.sum() if (w>0).all() else (_ for _ in ()).throw(ValueError('positive weights required'))
    F=[]; offsets=[]; base_rows=[]; base_rhs=[]
    for o in objs:
        c=arr(o['coeff'],(n,)); lo=float(o['lower']); hi=float(o['upper']); sense=o['sense']
        if not np.isfinite([lo,hi]).all() or hi<=lo or sense not in ('max','min'): raise ValueError('invalid objective')
        F.append(c/(hi-lo)*(1 if sense=='max' else -1)); offsets.append(-lo/(hi-lo) if sense=='max' else hi/(hi-lo))
        base_rows.extend([c,-c]); base_rhs.extend([hi,-lo])
        if model.get('nonDegradation',True):
            z=c@x0; base_rows.append(-c if sense=='max' else c); base_rhs.append(-z if sense=='max' else z)
    F=np.array(F); offsets=np.array(offsets); c=w@F; k=float(w@offsets); q=float(c@x0+k)
    if not np.isfinite(q) or q<-TOL or q>1+TOL: raise ValueError('invalid initial utility')
    D=lambda x: Decimal(str(x))
    r0=[D(r['limit']) for r in resources]; r1=[D(r.get('reference_limit',r['limit'])) for r in resources]
    if any(not a.is_finite() or not b.is_finite() or a<0 or b<a for a,b in zip(r0,r1)): raise ValueError('reference must expand current limits')
    R=arr([r.get('coeff',[0]*n) for r in resources],(p,n)) if p else np.empty((0,n))
    if (R<0).any(): raise ValueError('resource use coefficients must be nonnegative')
    uses=[[D(a.get('use',{}).get(name,0)) for name in names] for a in actions]
    if any(not v.is_finite() or v<0 for row in uses for v in row): raise ValueError('invalid intervention resource use')
    if any(set(a.get('use',{}))-set(names) for a in actions): raise ValueError('unknown resource')
    relax=arr([a.get('relax',[0]*h) for a in actions],(m,h)) if m else np.empty((0,h))
    scenarios=model.get('scenarios') or [{'name':'nominal','rhs':model.get('rhs',[])}]
    rhs=[arr(s['rhs'],(h,)) for s in scenarios]; mode=model.get('recourse','adaptive')
    if mode not in ('adaptive','static'): raise ValueError('invalid recourse')
    count=0; maxres=0.; gaps=[]
    def system(mask,cap):
        ids=[j for j in range(m) if mask>>j&1]; consumed=[sum((uses[j][i] for j in ids),Decimal(0)) for i in range(p)]
        if any(u>b for u,b in zip(consumed,cap)): return None
        rem=np.array([float(b-u) for b,u in zip(cap,consumed)])
        shift=relax[ids].sum(axis=0) if ids else np.zeros(h)
        M=np.vstack([A,R,np.array(base_rows)]); bs=[np.r_[b+shift,rem,base_rhs] for b in rhs]
        return M,bs,consumed
    def lp(M,b):
        nonlocal count,maxres
        count+=1
        if integer.any():
            result=milp(-c,integrality=integer,bounds=Bounds(np.zeros(n),ub),constraints=LinearConstraint(M,-np.inf,b),options={'mip_rel_gap':1e-9})
            if result.success and getattr(result,'mip_gap',None) is not None:gaps.append(float(result.mip_gap))
        else:result=linprog(-c,A_ub=M,b_ub=b,bounds=(0,None),method='highs')
        if result.status==2:return None
        if not result.success:raise RuntimeError(result.message)
        x=result.x
        # Check primal feasibility row by row, plus integrality and variable bounds.
        res=max(0.,float(np.max(M@x-b)),float(-np.min(x))); maxres=max(maxres,res)
        if np.any(M@x-b>TOL*np.maximum(1.,np.abs(b))) or np.any(x < -TOL) or np.any(x > ub+TOL):raise RuntimeError('primal feasibility')
        if integer.any() and np.max(np.abs(x[integer==1]-np.rint(x[integer==1])))>TOL:raise RuntimeError('integrality residual')
        if res>TOL*max(1.,float(np.max(np.abs(b)))):raise RuntimeError('primal residual')
        return float(c@x+k),x
    base=system(0,r0); M,bs,_=base
    if (x0<-TOL).any() or (x0>ub+TOL).any() or (integer.any() and np.max(np.abs(x0[integer==1]-np.rint(x0[integer==1])))>TOL) or any(np.max(M@x0-b)>TOL for b in bs):raise ValueError('baseline infeasible in at least one scenario')
    def evaluate(mask,cap):
        sys=system(mask,cap)
        if sys is None:return None
        M,bs,cons=sys
        if mode=='static':
            sol=lp(np.tile(M,(len(bs),1)),np.concatenate(bs)); sols=[sol]*len(bs)
        else:sols=[lp(M,b) for b in bs]
        if any(s is None for s in sols):return None
        return {'mask':mask,'actions':[a['name'] for j,a in enumerate(actions) if mask>>j&1], 'potential':min(s[0] for s in sols), 'action_use':dict(zip(names,map(str,cons))), 'targets':[{'scenario':s['name'],'decision':dict(zip(model['variables'],x.tolist())),'objectives':{o['name']:float(np.dot(o['coeff'],x)) for o in objs},'resource_use':{name:float(R[i]@x)+float(cons[i]) for i,name in enumerate(names)},'utility':v} for s,(v,x) in zip(scenarios,sols)]}
    cache={}
    def best(cap):
        key=tuple(cap)
        if key in cache:return cache[key]
        candidates=[z for mask in range(1<<m) if (z:=evaluate(mask,cap)) is not None]
        if not candidates: raise ValueError('no feasible policy')
        cache[key]=(max(candidates,key=lambda z:(z['potential'],-z['mask'].bit_count(),-z['mask'])),candidates)
        return cache[key]
    initial=evaluate(0,r0); current,coalitions=best(r0); ref,_=best(r1)
    V0=initial['potential']; Vc=current['potential']; Vr=ref['potential']; g=Vr-V0
    if min(V0-q,Vc-V0,Vr-Vc)<-TOL:raise RuntimeError('inconsistent nested resource potentials')
    paths=[]
    for f in map(Decimal,('0','.25','.5','.75','1')):
        cap=[a+f*(b-a) for a,b in zip(r0,r1)]; z,_=best(cap)
        paths.append({'fraction':float(f),'limits':dict(zip(names,map(str,cap))),'potential':z['potential'],'RCI':(z['potential']-V0)/g if g>TOL else None,'actions':z['actions']})
    # Local one-resource-at-a-time relaxation to its declared reference level; not causal.
    diagnostic=[]
    for i,name in enumerate(names):
        cap=r0.copy();cap[i]=r1[i];z,_=best(cap)
        diagnostic.append({'resource':name,'gain':z['potential']-Vc,'potential':z['potential']})
    grid=[]; r90=[]; interaction=[]
    # Grid front is relative to current capacity and expansion gain (not total recovery).
    if model.get('resource_grid',False):
        if p>4:raise ValueError('resource grid limited to four resources')
        for fs in itertools.product(map(Decimal,('0','.5','1')),repeat=p):
            cap=[a+f*(b-a) for a,b,f in zip(r0,r1,fs)];z,_=best(cap)
            grid.append({'limits':list(map(str,cap)),'potential':z['potential'],'fractions':list(map(float,fs))})
        if Vr-Vc>TOL:
            hits=[a for a in grid if a['potential']>=Vc+.9*(Vr-Vc)-TOL]
            def dom(a,b):
                av=list(map(D,a['limits']));bv=list(map(D,b['limits']))
                return all(x<=y for x,y in zip(av,bv)) and any(x<y for x,y in zip(av,bv))
            r90=[a for i,a in enumerate(hits) if not any(dom(b,a) for b in hits) and not any(b['limits']==a['limits'] for b in hits[:i])]
        for i,j in itertools.combinations(range(p),2):
            cap=r0.copy();cap[i]=r1[i];cap[j]=r1[j];z,_=best(cap)
            interaction.append({'resources':[names[i],names[j]],'interaction':z['potential']-diagnostic[i]['potential']-diagnostic[j]['potential']+Vc})
    return {'resource_names':names,'grid':grid,'R90_expansion_grid':r90,'resource_interactions':interaction,'model':model.get('name','MORE'),'backend':'MILP/HiGHS' if integer.any() else 'LP/HiGHS','max_reported_mip_gap':max(gaps) if gaps else None,'recourse':mode,'Q':q,'V0':V0,'V_current':Vc,'V_reference':Vr,'MOEI':q/V0 if V0>TOL else None,'internal_gain':V0-q,'action_gain_current':Vc-V0,'resource_expansion_gain':Vr-Vc,'total_gain':Vr-q,'conservation_residual':(Vr-q)-((V0-q)+(Vc-V0)+(Vr-Vc)),'RCI_current':(Vc-V0)/g if g>TOL else None,'initial':initial,'current':current,'reference':ref,'coalitions_current':coalitions,'path_samples':paths,'diagnostic':diagnostic,'lp_calls':count,'max_primal_residual':maxres}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('model');ap.add_argument('--out');args=ap.parse_args(); data=json.loads(Path(args.model).read_text()); result=solve(data); out=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)
    if args.out: Path(args.out).write_text(out+'\n')
    else: print(out)
