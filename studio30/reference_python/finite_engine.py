"""Finite decision oracle: works with evaluated nonlinear/simulation candidates.
Optimal only over the supplied finite set, not the underlying continuous model.
"""
import math
from itertools import product

def solve_finite(decisions, scenarios, evaluate, objectives, resources, baseline, mode='static', nondegradation=True):
    # evaluate(decision, scenario) returns (objective values, resource use), or None if infeasible.
    if mode not in ('static','adaptive') or not decisions or not scenarios or baseline not in decisions: raise ValueError('invalid finite model')
    w=[o.get('weight',1) for o in objectives]; sw=sum(w)
    if not objectives or any(not math.isfinite(x) or x<=0 for x in w):raise ValueError('weights')
    for o in objectives:
        if o['sense'] not in ('max','min') or not math.isfinite(o['lower']) or not math.isfinite(o['upper']) or o['upper']<=o['lower']:raise ValueError('objective anchors')
    r0=[r['limit'] for r in resources];r1=[r.get('reference_limit',r['limit']) for r in resources]
    if any(not math.isfinite(a) or not math.isfinite(b) or a<0 or b<a for a,b in zip(r0,r1)):raise ValueError('resource limits')
    table={}
    for i,d in enumerate(decisions):
        for j,s in enumerate(scenarios):
            row=evaluate(d,s)
            if row is None:continue
            f,u=row
            if len(f)!=len(objectives) or len(u)!=len(resources) or not all(math.isfinite(v) for v in [*f,*u]) or any(v<0 for v in u):raise ValueError('invalid oracle record')
            if any(v<o['lower'] or v>o['upper'] for v,o in zip(f,objectives)):continue
            z=[(v-o['lower'])/(o['upper']-o['lower']) if o['sense']=='max' else (o['upper']-v)/(o['upper']-o['lower']) for v,o in zip(f,objectives)]
            table[i,j]={'decision':d,'scenario':s,'objectives':f,'resource_use':u,'z':z,'utility':sum(a*b for a,b in zip(w,z))/sw}
    bi=decisions.index(baseline); base=[table.get((bi,j)) for j in range(len(scenarios))]
    if any(t is None or any(v>c for v,c in zip(t['resource_use'],r0)) for t in base):raise ValueError('baseline infeasible')
    q=min(t['utility'] for t in base)
    def best(cap):
        rows=[]
        for j in range(len(scenarios)):
            rows.append({i:t for (i,k),t in table.items() if k==j and all(v<=c for v,c in zip(t['resource_use'],cap)) and (not nondegradation or all(v>=b-1e-12 for v,b in zip(t['z'],base[j]['z'])))})
        if mode=='adaptive':targets=[max(r.values(),key=lambda t:t['utility']) for r in rows]
        else:
            common=set.intersection(*(set(r) for r in rows)); i=max(sorted(common),key=lambda i:min(r[i]['utility'] for r in rows));targets=[r[i] for r in rows]
        return {'potential':min(t['utility'] for t in targets),'targets':targets}
    cur=best(r0);ref=best(r1);v=cur['potential'];vr=ref['potential']
    return {'backend':'finite enumeration','scope':'supplied candidates only','recourse':mode,'evaluations':len(decisions)*len(scenarios),'Q':q,'V0':v,'V_current':v,'V_reference':vr,'MOEI':q/v if v>0 else None,'internal_gain':v-q,'resource_expansion_gain':vr-v,'current':cur,'reference':ref}
