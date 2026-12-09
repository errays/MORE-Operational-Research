from pathlib import Path
import sys,json,subprocess,math,itertools,csv
import numpy as np
from scipy.optimize import linprog
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'reference_python'))
from advanced_reference import generate,verify,nlp
R=P/'results/advanced';R.mkdir(exist_ok=True);E=P/'advanced_examples';checks=[];diffs=[]
def read(p):return json.loads(p.read_text())
def write(p,m):p.write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
def run(m,tag):
    f=R/'_test_model.json';write(f,m)
    cmds=[[str(P/'bin/more-linux-amd64'),str(f)],['node',str(P/'source/cli.js'),str(f)]]
    outs=[json.loads(subprocess.check_output(c,text=True)) for c in cmds]
    for i,o in enumerate(outs):write(R/(tag+('_go.json' if i==0 else '_js.json')),o)
    return outs

def compare(a,b,ignore=('version',)):
    if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):
        d=abs(a-b);diffs.append(d);assert d<=1e-8*max(1,abs(a),abs(b)),(a,b);return
    if isinstance(a,dict):
        assert set(a)-set(ignore)==set(b)-set(ignore),(a.keys(),b.keys())
        for k in a:
            if k not in ignore:compare(a[k],b[k],ignore)
    elif isinstance(a,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):compare(x,y,ignore)
    else:assert a==b,(a,b)

for f in sorted(E.glob('*.json')):
    m=read(f);a,b=run(m,f.stem)
    if m['mode']=='nlp':
        # Local searches may legitimately land at different candidates. Compare validity and quality, not coordinate identity.
        for o in (a,b):assert o['max_scaled_violation']<=1e-7 and o['objectives'][0]<.005
        ref=nlp(m);write(R/'nlp_scipy.json',ref);assert ref['objectives'][0]<1e-8
    else:compare(a,b)
    checks.append(f'{f.stem}: Go and JS executed, checked')
# Exact exhaustive DP by policy enumeration on the example (all state-action choices).
def brute_dp(m):
    states=[(i,s) for i,stage in enumerate(m['stages']) for s in stage];acts=[m['stages'][i][s]['actions'] for i,s in states];best=-math.inf;n=0
    for p in itertools.product(*acts):
        policy=dict(zip(states,p));v=m['terminal'].copy()
        for i in reversed(range(len(m['stages']))):
            nv={}
            for s in m['stages'][i]:
                a=policy[i,s];vals=[(t['p'],v[t['state']]) for t in a['next'] if t['p']>0];z=sum(p*w for p,w in vals) if m.get('risk','expected')=='expected' else min(w for p,w in vals);nv[s]=a['reward']+m.get('discount',1)*z
            v=nv
        best=max(best,v[m['initial']]);n+=1
    return best,n
policies=0
for name in ['13_stochastic','14_dynamic']:
    m=read(E/(name+'.json'));v,n=brute_dp(m);policies+=n;assert abs(read(R/(name+'_go.json'))['V']-v)<1e-10;checks.append(name+': exhaustive policy enumeration')
m=read(E/'13_stochastic.json');m['risk']='worst';a,b=run(m,'worst_stochastic');compare(a,b);v,n=brute_dp(m);policies+=n;assert abs(a['V']-v)<1e-10;checks.append('Nested worst-case DP independently enumerated')
# Pareto finite independent pair test; continuous objective polygon via independent vertex enumeration.
f=read(E/'11_pareto.json');assert [x['id'] for x in read(R/'11_pareto_go.json')['front']]==['A','B','C'];checks.append('Unsupported finite Pareto point B retained')
m=read(E/'12_pareto_lp.json');A=np.vstack([m['A'],-np.eye(2)]);b=np.r_[m['b'],0,0];vertices=[]
for i,j in itertools.combinations(range(len(b)),2):
    if abs(np.linalg.det(A[[i,j]]))>1e-12:
        x=np.linalg.solve(A[[i,j]],b[[i,j]])
        if np.all(A@x<=b+1e-9):vertices.append(x)
front=[x for x in vertices if not any(np.all(y>=x-1e-10) and np.any(y>x+1e-10) for y in vertices)];a=read(R/'12_pareto_lp_go.json')['front'];assert all(any(np.linalg.norm(x-y['values'])<1e-8 for y in a) for x in front) and all(any(np.linalg.norm(x-y['values'])<1e-8 for x in front) for y in a);checks.append('Continuous Pareto vertices checked by independent enumeration')
# Independent LP derivation for fuzzy example, plus alpha sensitivity.
for alpha in [0,.25,.5,.75,1]:
    m=read(E/'15_fuzzy.json');m['alpha']=alpha;a,b=run(m,'fuzzy_alpha_'+str(alpha));compare(a,b);rhs=8+2*alpha
    sol=linprog([0,0,-1],A_ub=[[1,1,0],[2,1,0],[-3,-2,28],[2,4,40],[0,0,1]],b_ub=[rhs,14,0,40,1],method='highs');assert sol.success and abs(-sol.fun-a['lambda'])<1e-9
checks.append('Five fuzzy alpha cuts checked against independently formulated HiGHS LP')
# Generate exact rational primal-dual witnesses independently, verify all three engines.
rng=np.random.default_rng(17);certs=0;lp_calls=0
for i in range(30):
    n=3;A=np.vstack([np.eye(n,dtype=int),rng.integers(1,6,(3,n))]);b=np.r_[rng.integers(2,9,n),rng.integers(8,25,3)];c=rng.integers(1,8,n);m={'A':A.tolist(),'b':b.tolist(),'c':c.tolist()};g=generate(m);lp_calls+=2;assert g['certified'];certs+=1
    witness=g['witness'];a,b=run(witness,'cert_'+str(i).zfill(2));compare(a,b);r=verify(witness);assert a['certified'] and r['certified'];compare(r,{k:a[k] for k in r});
checks.append('30 independently generated exact rational certificates, 60 HiGHS solves')
m=read(E/'18_certificate.json');m['y']=['1','1','0'];a,b=run(m,'cert_bad');compare(a,b);assert not a['certified'] and not a['dual_feasible'];checks.append('Invalid dual rejected')
# Independent analytic Erlang C steady-state check (simulation finite horizon/warmup is approximate).
m=read(E/'16_simulation.json');a=read(R/'16_simulation_go.json');analytic=[]
for s in a['summary']:
    k=int(s['id']);lam,mu=m['arrival_rate'],m['service_rate'];load=lam/mu;rho=load/k;tail=load**k/math.factorial(k)/(1-rho);pw=tail/(sum(load**i/math.factorial(i) for i in range(k))+tail);w=pw/(k*mu-lam);sim=s['validation_objectives'][0];analytic.append({'servers':k,'analytic_wait':w,'simulation_wait':sim,'abs_error':abs(sim-w)});assert abs(sim-w)<.04
write(R/'simulation_erlang_reference.json',analytic);checks.append('Simulated waits checked against Erlang-C steady-state approximation')
# Test nonlinear equality and active inequality with analytic solution x=y=1, sum=2.
x=['x',0];y=['x',1];m={'mode':'nlp','bounds':[[0,2],[0,2]],'baseline':[2,0],'objectives':[{'sense':'min','lower':0,'upper':8,'expr':['add',['pow',x,2],['pow',y,2]]}],'constraints':[{'expr':['add',x,y],'sense':'eq','rhs':2,'scale':2}],'starts':4,'iterations':100};a,b=run(m,'nlp_equality');ref=nlp(m);write(R/'nlp_equality_scipy.json',ref);assert all(abs(v['objectives'][0]-2)<1e-5 and v['max_scaled_violation']<=1e-7 for v in [a,b]);checks.append('NLP equality constraint checked against analytic solution')
# Invalid models fail explicitly, not fake optima.
invalid=[]
m=read(E/'13_stochastic.json');m['stages'][0]['start']['actions'][0]['next'][0]['p']=.2;invalid.append(m)
m=read(E/'10_nlp.json');m['baseline']=[5,0];invalid.append(m)
m=read(E/'16_simulation.json');m['arrival_rate']=10;invalid.append(m)
m=read(E/'17_arena.json');m['records'].append(m['records'][0]);invalid.append(m)
for m in invalid:
    p=R/'_test_model.json';write(p,m)
    for cmd in [[str(P/'bin/more-linux-amd64'),str(p)],['node',str(P/'source/cli.js'),str(p)]]:assert subprocess.run(cmd,capture_output=True).returncode!=0
checks.append('4 malformed/infeasible models rejected in each engine')
(R/'_test_model.json').unlink(missing_ok=True)
summary={'checks':checks,'examples':9,'cross_engine_comparison_max_abs':max(diffs),'comparison_numeric_values':len(diffs),'independently_enumerated_policies':policies,'exact_certificates':certs,'HiGHS_calls':lp_calls+5,'invalid_cases_each_engine':len(invalid),'nlp_scipy':read(R/'nlp_scipy.json')['objectives'],'simulation_analytic':analytic};write(R/'validation.json',summary);print(json.dumps(summary,indent=2))
