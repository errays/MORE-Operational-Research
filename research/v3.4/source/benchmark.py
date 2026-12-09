"""Exploratory decision benchmark. Test outcomes never used for selecting policies."""
from pathlib import Path
import sys, json, hashlib, itertools, platform
import numpy as np, pandas as pd, scipy
from scipy.optimize import milp, Bounds, LinearConstraint
P=Path(__file__).resolve().parents[1]; O=P/'results';O.mkdir(exist_ok=True)
M=8; pairs=list(itertools.combinations(range(M),2)); masks=np.array(list(itertools.product([0,1],repeat=M)),dtype=int); Z=np.c_[masks,np.array([masks[:,i]*masks[:,j] for i,j in pairs]).T]
regimes=['additive','complements','substitutes','shift']; methods=['MORE_maximin','mean_exact','minimax_regret','additive_exact','greedy_mean','no_action']; rows=[]; checks=[]; raw_inputs={}; rng=np.random.default_rng(34001)
def scenarios(base,sy,n,shift=False):
    # additive shocks common to all decisions within a scenario; interactions uncertain too
    main=base+rng.normal(0,3,(n,M))+rng.normal(0,2,(n,1))
    inter=sy+rng.normal(0,1.5,(n,len(pairs)))
    if shift: main[:,:4]-=5; inter[:,::2]-=3
    return np.c_[main,inter]
def verify_milp(c,b,coef,expected):
    n=M+len(pairs)+1; A=[]; ub=[]
    for i in range(len(b)):
        a=np.zeros(n);a[:M]=c[i];A.append(a);ub.append(b[i])
    for k,(i,j) in enumerate(pairs):
        z=M+k
        for v in (i,j):
            a=np.zeros(n);a[z]=1;a[v]=-1;A.append(a);ub.append(0)
        a=np.zeros(n);a[i]=1;a[j]=1;a[z]=-1;A.append(a);ub.append(1)
    for v in coef:
        A.append(np.r_[-v,1]);ub.append(0)
    r=milp(np.r_[np.zeros(n-1),-1.],integrality=np.r_[np.ones(M),np.zeros(n-M)],bounds=Bounds(np.r_[np.zeros(n-1),-np.inf],np.r_[np.ones(n-1),np.inf]),constraints=LinearConstraint(A,-np.inf,ub),options={'mip_rel_gap':0});assert r.success and abs(-r.fun-expected)<1e-6,(r.message,r.fun,expected)
    return float(abs(-r.fun-expected))
for reg in regimes:
 for i in range(40):
    c=rng.integers(1,9,(3,M)); b=np.maximum(1,np.floor(c.sum(1)*rng.uniform(.30,.60,3)).astype(int)); feasible=np.flatnonzero(np.all(masks@c.T<=b,axis=1)); f=Z[feasible]
    base=rng.uniform(1,9,M); sy={'additive':lambda:np.zeros(len(pairs)), 'complements':lambda:rng.uniform(0,6,len(pairs)), 'substitutes':lambda:rng.uniform(-6,0,len(pairs)), 'shift':lambda:rng.uniform(-3,6,len(pairs))}[reg]()
    tr=scenarios(base,sy,24); te=scenarios(base,sy,128,reg=='shift'); raw_inputs[f"{reg}_{i}_C"]=c; raw_inputs[f"{reg}_{i}_b"]=b; raw_inputs[f"{reg}_{i}_train"]=tr; raw_inputs[f"{reg}_{i}_test"]=te; train=tr@f.T; test=te@f.T; mu=train.mean(0); mn=train.min(0); rr=(train.max(1)[:,None]-train).max(0)
    pick={'MORE_maximin':int(np.argmax(mn)),'mean_exact':int(np.argmax(mu)),'minimax_regret':int(np.argmin(rr)),'additive_exact':int(np.argmax(f[:,:M]@tr[:,:M].mean(0))),'no_action':0}
    # greedy incremental mean gain per total relative resource use; stop at nonpositive marginal
    pos=0
    while True:
        options=[]
        for j in range(M):
            if f[pos,j]:continue
            nxt=np.flatnonzero(np.all(f[:,:M]==(f[pos,:M]+np.eye(M,dtype=int)[j]),axis=1))
            if len(nxt):
                k=int(nxt[0]); gain=mu[k]-mu[pos]
                if gain>1e-12:options.append((gain/np.sum(c[:,j]/b),-j,k))
        if not options:break
        pos=max(options)[2]
    pick['greedy_mean']=pos
    if i<4:checks.append({'regime':reg,'instance':i,'abs_difference':verify_milp(c,b,tr,mn.max())})
    oracle=test.max(1); best_fixed=test.mean(0).max()
    for meth,j in pick.items():
        x=f[j,:M]; assert np.all(c@x<=b); g=test[:,j]; regret=oracle-g; assert min(regret)>=-1e-9
        rows.append(dict(regime=reg,instance=i,method=meth,mask=''.join(map(str,x)),feasible=True,train_mean=mu[j],train_worst=mn[j],mean_gain=g.mean(),tail10_gain=np.sort(g)[:13].mean(),negative_rate=np.mean(g<0),mean_regret=regret.mean(),p90_regret=np.quantile(regret,.9),worst_regret=regret.max(),fixed_oracle_gap=best_fixed-g.mean(),mean_oracle=oracle.mean(),resource_use_1=(c@x/b)[0],resource_use_2=(c@x/b)[1],resource_use_3=(c@x/b)[2]))
np.savez_compressed(O/"synthetic_inputs.npz",**raw_inputs)
df=pd.DataFrame(rows);df.to_csv(O/'simulated_decisions.csv',index=False,float_format='%.12g'); metrics=['mean_gain','tail10_gain','negative_rate','mean_regret','p90_regret','fixed_oracle_gap']; summary=df.groupby(['regime','method'])[metrics].mean().reset_index();summary.to_csv(O/'simulation_summary.csv',index=False,float_format='%.12g')
# independent instance is the resampling unit, not scenario; exploratory unadjusted paired intervals
brng=np.random.default_rng(34002); contrasts=[]
for reg in regimes:
 a=df[df.regime==reg].pivot(index='instance',columns='method',values=metrics)
 for comp in ['mean_exact','minimax_regret','additive_exact','greedy_mean']:
  for metric in ['mean_gain','tail10_gain','mean_regret']:
   diff=(a[metric]['MORE_maximin']-a[metric][comp]).to_numpy(); boot=diff[brng.integers(0,len(diff),(4000,len(diff)))].mean(1)
   contrasts.append(dict(regime=reg,comparator=comp,metric=metric,mean_difference=diff.mean(),ci_low=np.quantile(boot,.025),ci_high=np.quantile(boot,.975)))
pd.DataFrame(contrasts).to_csv(O/'paired_contrasts.csv',index=False,float_format='%.12g')
# Retrospective surveillance task: choose at most 3 regions for attention; no intervention causal effect.
hp=Path(sys.argv[1]); h=pd.read_csv(hp); cols=['Admissions','Consultations spécialisées','Chirurgies']; yrs=sorted(h['Année activité'].unique()); codes=sorted(h.Code.unique()); assert len(h)==96 and len(codes)==12 and not h.duplicated(['Année activité','Code']).any(); out=[]
for exclude in [False,True]:
 cc=[x for x in codes if not(exclude and x=='R10')]; k=3
 for weights in [[1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]]:
  for year in range(2021,2025):
   a=h[h.Code.isin(cc)].sort_values(['Année activité','Code']); raw=np.stack([a[a['Année activité']==y][cols].to_numpy(float)/a[a['Année activité']==y].Population.to_numpy(float)[:,None]*100000 for y in yrs]); assert np.isfinite(raw).all() and (raw>=0).all()
   # anchoring to 2017 only, available before all decisions
   scale=np.median(raw[0],axis=0); q=(raw/scale)@weights; t=yrs.index(year); drops=np.maximum(0,q[:t-1]-q[1:t]); target=np.maximum(0,q[t-1]-q[t]); plans=np.array(list(itertools.combinations(range(len(cc)),k))); scen=drops[:,plans].sum(2); actual=target[plans].sum(1); optimum=actual.max()
   # maximin of prior annual drop capture; tie break by prior average, then fixed lexicographic order
   im=int(np.lexsort((np.arange(len(plans)), -scen.mean(0),-scen.min(0)))[0]); selections={'MORE_maximin':im,'mean_exact':int(np.argmax(scen.mean(0))),'last_change':int(np.argmax(scen[-1])),'lowest_activity':int(np.argmin(q[t-1][plans].sum(1)))}
   for method,j in selections.items():out.append(dict(exclude_R10=exclude,weights=str(weights),year=year,method=method,regions=';'.join(cc[x] for x in plans[j]),observed_capture=actual[j],oracle_capture=optimum,regret=optimum-actual[j],capture_ratio=actual[j]/optimum if optimum>0 else np.nan,feasible=True))
   out.append(dict(exclude_R10=exclude,weights=str(weights),year=year,method='random_uniform_expected',regions='',observed_capture=actual.mean(),oracle_capture=optimum,regret=optimum-actual.mean(),capture_ratio=actual.mean()/optimum if optimum>0 else np.nan,feasible=True))
hd=pd.DataFrame(out);hd.to_csv(O/'health_retrospective.csv',index=False,float_format='%.12g'); hs=hd.groupby(['exclude_R10','weights','method'])[['observed_capture','regret','capture_ratio']].mean().reset_index();hs.to_csv(O/'health_summary.csv',index=False,float_format='%.12g')
report=dict(versions=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__),seed=34001,instances=160,training_scenarios=24,test_scenarios=128,policies=6,portfolio_candidates=256,all_feasible=bool(df.feasible.all()),milp_checks=checks,max_milp_difference=max(x['abs_difference'] for x in checks),health_input_sha256=hashlib.sha256(hp.read_bytes()).hexdigest(),health_rows=len(h),health_target_years=[2021,2022,2023,2024],limitations=['Synthetic gains are simulated, not observed intervention effects','Retrospective monitoring captures observed declines, not effects of interventions','No independent human replication','Exploratory intervals, no multiplicity adjustment','Health data provenance not independently audited here; repeated regions and years','MORE maximin equals conventional maximin on same model'])
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(summary.to_string(index=False));print(hs[(~hs.exclude_R10)&(hs.weights==str([1/3]*3))].to_string(index=False));print('MILP max error',report['max_milp_difference'])
