"""Independent SciPy/HiGHS reference + native Go / Node verification.
Run from any directory with Python 3.10+, scipy, numpy, Go, Node installed.
"""
import json, subprocess, sys, tempfile, pathlib, math, random, os
from decimal import Decimal
import numpy as np
P=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'reference_python'))
from engine import solve
from finite_engine import solve_finite
ROOT=P/'results';ROOT.mkdir(exist_ok=True)
TOL=2e-7
stats={'examples':0,'random_models':0,'special_models':0,'python_lp_milp_calls':0,'go_lp_nodes':0,'js_lp_nodes':0,'finite_evaluations_per_engine':0,'max_abs_difference_go_highs':0.,'max_abs_difference_js_highs':0.,'max_abs_difference_go_js':0.,'max_primal_violation_checked':0.,'max_integer_residual_checked':0.,'rejected_models':0,'details':[]}
node_script="const fs=require('fs'),e=require(process.argv[1]);try{console.log(JSON.stringify(e.solveUniversal25(JSON.parse(fs.readFileSync(0,'utf8')))))}catch(err){console.error(err.message);process.exit(1)}"
def native(model,tmp,binary):
    s=json.dumps(model,ensure_ascii=False,allow_nan=False);f=tmp/'model.json';f.write_text(s)
    a=subprocess.run([str(binary),str(f)],capture_output=True,text=True,check=True)
    b=subprocess.run(['node','-e',node_script,str(P/'source/engine.js')],input=s,capture_output=True,text=True,check=True)
    return json.loads(a.stdout),json.loads(b.stdout)
def equal(a,b,k):
    if a is None or b is None:
        assert a is None and b is None,(k,a,b);return 0.
    d=abs(a-b);assert math.isfinite(d) and d<=TOL,(k,a,b,d);return d

def inspect_targets(m,r):
    if m.get('mode')=='finite':return
    types=m.get('types',['continuous']*len(m['variables']));scenarios=m.get('scenarios') or [dict(name='nominal',rhs=m.get('rhs',[]))];objs=m['objectives'];w=np.array([o.get('weight',1) for o in objs]);w=w/w.sum();x0=np.array(m['baseline']);actions=m.get('actions',[])
    for key in ['initial','current','reference']:
        item=r[key];vals=[];xs=[]
        for t,s in zip(item['targets'],scenarios):
            x=np.array([t['decision'][v] for v in m['variables']]);xs.append(x);assert t['scenario']==s['name']
            act=[a for j,a in enumerate(actions) if item['mask']>>j&1];shift=np.sum([a.get('relax',[0]*len(s['rhs'])) for a in act],axis=0) if act else np.zeros(len(s['rhs']));res=max(0.,float(-min(x)))
            for row,b in zip(m.get('A',[]),np.array(s['rhs'])+shift):res=max(res,float(np.dot(row,x)-b))
            for g in m.get('resources',[]):
                use=sum(Decimal(str(a.get('use',{}).get(g['name'],0))) for a in act);lim=Decimal(str(g.get('reference_limit',g['limit']) if key=='reference' else g['limit']));assert use<=lim
                u=float(np.dot(g.get('coeff',[0]*len(x)),x))+float(use);res=max(res,u-float(lim));equal(u,t['resource_use'][g['name']],'resource_use')
            for j,typ in enumerate(types):
                if typ!='continuous':
                    z=abs(x[j]-round(x[j]));stats['max_integer_residual_checked']=max(stats['max_integer_residual_checked'],float(z));assert z<=TOL
                if typ=='binary':res=max(res,x[j]-1)
            z=[]
            for o in objs:
                v=float(np.dot(o['coeff'],x));q0=float(np.dot(o['coeff'],x0));lo=o['lower'];hi=o['upper'];res=max(res,lo-v,v-hi);equal(v,t['objectives'][o['name']],'objective')
                if m.get('nonDegradation',True):res=max(res,q0-v if o['sense']=='max' else v-q0)
                z.append((v-lo)/(hi-lo) if o['sense']=='max' else (hi-v)/(hi-lo))
            v=float(w@z);equal(v,t['utility'],'utility');vals.append(v);stats['max_primal_violation_checked']=max(stats['max_primal_violation_checked'],float(res));assert res<=TOL*max(1,max(abs(float(y)) for y in x)),(key,res)
        equal(min(vals),item['potential'],key)
        if r['recourse']=='static':assert all(np.allclose(xs[0],x,atol=TOL,rtol=0) for x in xs)

def compare(model,py,go,js,name):
    differences=[0.,0.,0.]
    def cmp(a,b,c,k):
        for i,d in enumerate([equal(a,b,k),equal(a,c,k),equal(b,c,k)]):differences[i]=max(differences[i],d)
    for k in ('Q','V0','V_current','V_reference','MOEI','internal_gain','resource_expansion_gain','action_gain_current','RCI_current'):
        if k in py:cmp(py[k],go[k],js[k],k)
    for k in ('initial','current','reference'):
        if k in py:cmp(py[k]['potential'],go[k]['potential'],js[k]['potential'],k)
    for group,field in [('path_samples','potential'),('diagnostic','gain'),('grid','potential'),('resource_interactions','interaction')]:
        a,b,c=(r.get(group,[]) for r in (py,go,js));assert len(a)==len(b)==len(c),(name,group)
        for x,y,z in zip(a,b,c):cmp(x[field],y[field],z[field],group)
    def front(r):return {tuple(Decimal(str(v)) for v in x['limits']) for x in r.get('R90_expansion_grid',[])}
    assert front(py)==front(go)==front(js),(name,'R90')
    def coal(r):return {a['mask']:a['potential'] for a in r.get('coalitions_current',[])}
    a,b,c=map(coal,(py,go,js));assert a.keys()==b.keys()==c.keys(),(name,'coalitions');
    for k in a:cmp(a[k],b[k],c[k],'coalition')
    for r in (go,js):inspect_targets(model,r)
    for i,k in enumerate(('max_abs_difference_go_highs','max_abs_difference_js_highs','max_abs_difference_go_js')):stats[k]=max(stats[k],differences[i])
    stats['python_lp_milp_calls']+=py.get('lp_calls',0);stats['go_lp_nodes']+=go.get('lp_nodes',0);stats['js_lp_nodes']+=js.get('lp_nodes',0);stats['finite_evaluations_per_engine']+=py.get('evaluations',0)
    stats['details'].append(dict(name=name,go_error=differences[0],js_error=differences[1],Q=py['Q'],V0=py['V0'],V_current=py['V_current'],V_reference=py['V_reference']))

def make_random(rng,k):
    # Nontrivial mixed objectives with explicit baseline and finite variable capacities.
    n=3;x0=[1,1,1];types=['integer','continuous','binary'] if k%2 else ['continuous']*3
    A=[[1,0,0],[0,1,0],[0,0,1],[-1,-1,0]];rhs=[rng.randint(2,5),rng.randint(2,5),1 if types[2]=='binary' else 3,-2]
    obj=[dict(name='service',coeff=[rng.randint(1,6) for _ in range(n)],lower=0,upper=70,sense='max',weight=2),dict(name='load',coeff=[rng.randint(1,5) for _ in range(n)],lower=0,upper=60,sense='min',weight=1)]
    res=[dict(name='staff',coeff=[2,1,2],limit=9,reference_limit=13),dict(name='equipment',coeff=[1,2,1],limit=8,reference_limit=12)]
    return dict(name='random_'+str(k),variables=['x','y','z'],types=types,baseline=x0,objectives=obj,A=A,scenarios=[dict(name='normal',rhs=rhs),dict(name='stress',rhs=[max(1,rhs[0]-1),rhs[1],rhs[2],-2])],resources=res,actions=[dict(name='training',relax=[2,0,0,0],use={'staff':1}),dict(name='reorg',relax=[0,1,0,0],use={'equipment':'0.5'})],recourse='static' if k%3==0 else 'adaptive',nonDegradation=(k%4==0),resource_grid=(k%4==0))

with tempfile.TemporaryDirectory() as t:
    tmp=pathlib.Path(t);binary=tmp/('more.exe' if os.name=='nt' else 'more');subprocess.run(['go','build','-o',str(binary),str(P/'source/main.go')],check=True)
    for f in sorted((P/'examples').glob('*.json')):
        m=json.loads(f.read_text());a,b=native(m,tmp,binary)
        if m.get('mode')=='finite':py=solve_finite(m['decisions'],m['scenarios'],lambda mu,la:([1/(mu-la),mu],[mu]) if mu>la else None,m['objectives'],m['resources'],m['decisions'][m['baseline_index']],m['recourse'],m['nonDegradation'])
        else:py=solve(m)
        compare(m,py,a,b,f.stem);stats['examples']+=1
        for k,v in [('go',a),('js',b),('python',py)]: (ROOT/f'{f.stem}_{k}.json').write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    rng=random.Random(20261209)
    for k in range(30):
        m=make_random(rng,k);a,b=native(m,tmp,binary);compare(m,solve(m),a,b,m['name']);stats['random_models']+=1
    # Static/adaptive gap, no resources or actions, exact decimal tiny action, mixed scaling.
    obj=dict(name='output',coeff=[1,1],lower=0,upper=1,sense='max')
    base=dict(name='recourse',variables=['x','y'],baseline=[0,0],objectives=[obj],A=[[1,0],[0,1]],scenarios=[dict(name='a',rhs=[1,0]),dict(name='b',rhs=[0,1])])
    cases=[dict(base,recourse=mode) for mode in ['static','adaptive']]
    cases.append(dict(name='tiny_resource',variables=['x'],baseline=[1],objectives=[dict(name='output',coeff=[1],lower=0,upper=2,sense='max')],A=[[1]],rhs=[1],resources=[dict(name='time',limit='0',reference_limit='0.0000000001')],actions=[dict(name='action',relax=[1],use={'time':'0.0000000001'})]))
    cases.append(dict(name='no_resources',variables=['x'],baseline=[1],objectives=[dict(name='output',coeff=[1],lower=0,upper=2,sense='max')],A=[[1]],rhs=[2]))
    for m in cases:
        a,b=native(m,tmp,binary);compare(m,solve(m),a,b,m['name']+'_'+m.get('recourse',''));stats['special_models']+=1
        if m['name']=='tiny_resource':assert a['current']['mask']==b['current']['mask']==0 and a['reference']['mask']==b['reference']['mask']==1
    # HiGHS may discard 1e-10 coefficients: independent analytic test of mixed scale, not HiGHS comparison.
    m=dict(name='mixed_scaling',variables=['x','y'],baseline=[0,0],objectives=[dict(name='utility',coeff=[1e-10,1],lower=0,upper=1,sense='max')],A=[[1,0],[0,1]],rhs=[5e9,0]);a,b=native(m,tmp,binary);assert abs(a['V0']-.5)<1e-8 and abs(b['V0']-.5)<1e-8;stats['special_models']+=1;stats['mixed_scale_analytic']={'go':a['V0'],'js':b['V0'],'expected':.5}
    # Finite candidate static vs adaptive, independently evaluated Python oracle.
    for mode in ['static','adaptive']:
        m=dict(mode='finite',kind='table',name='finite_recourse',decisions=['A','B'],scenarios=['a','b'],baseline_index=0,nonDegradation=False,recourse=mode,objectives=[dict(name='score',sense='max',lower=0,upper=1)],resources=[],records=[dict(decision=i,scenario=j,objectives=[int(i==j)],resource_use=[]) for i in range(2) for j in range(2)])
        a,b=native(m,tmp,binary);py=solve_finite(m['decisions'],m['scenarios'],lambda d,s:([int(d.lower()==s)],[]),m['objectives'],[],'A',mode,False);compare(m,py,a,b,'finite_'+mode);stats['special_models']+=1
    invalid=[dict(base,baseline=[1,1]),dict(cases[2],resources=[dict(name='time',limit=1,reference_limit=0)]),dict(json.loads((P/'examples/06_assignment.json').read_text()),baseline=[.5]*4)]
    for m in invalid:
        try:native(m,tmp,binary)
        except subprocess.CalledProcessError:pass
        else:raise AssertionError('invalid accepted in Go')
        x=subprocess.run(['node','-e',node_script,str(P/'source/engine.js')],input=json.dumps(m),capture_output=True,text=True);assert x.returncode!=0
        stats['rejected_models']+=1
(ROOT/'integration_validation.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in stats.items() if k!='details'},indent=2))
