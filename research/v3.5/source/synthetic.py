"""Fresh simulation: train/validation/test separation. Exploratory, not preregistered."""
from pathlib import Path
import itertools,json, numpy as np,pandas as pd
O=Path(__file__).resolve().parents[1]/'results';O.mkdir(exist_ok=True)
M=8;pairs=list(itertools.combinations(range(M),2)); X=np.array(list(itertools.product([0,1],repeat=M))); Z=np.c_[X,np.stack([X[:,i]*X[:,j] for i,j in pairs],axis=1)]
regimes=['additive','complements','substitutes','shift']; etas=np.linspace(0,1,11);rng=np.random.default_rng(35001); rows=[]; inputs={}
def tail(a,alpha=.1):
    n=a.shape[0];k=int(np.floor(n*alpha));frac=n*alpha-k;s=np.sort(a,axis=0);return (s[:k].sum(axis=0)+(frac*s[k] if frac else 0))/(alpha*n)
def objective(a,e):return (1-e)*a.mean(0)+e*tail(a)
def scen(base,sy,n,shift=False):
    main=base+rng.normal(0,3,(n,M))+rng.normal(0,2,(n,1)); inter=sy+rng.normal(0,1.5,(n,len(pairs)))
    if shift:main[:,:4]-=5;inter[:,::2]-=3
    return np.c_[main,inter]
for reg in regimes:
 for i in range(80):
    c=rng.integers(1,9,(3,M));b=np.maximum(1,np.floor(c.sum(1)*rng.uniform(.30,.60,3)).astype(int));f=Z[np.all(X@c.T<=b,axis=1)];base=rng.uniform(1,9,M);sy={'additive':lambda:np.zeros(len(pairs)),'complements':lambda:rng.uniform(0,6,len(pairs)),'substitutes':lambda:rng.uniform(-6,0,len(pairs)),'shift':lambda:rng.uniform(-3,6,len(pairs))}[reg]()
    tr=scen(base,sy,24);va=scen(base,sy,24);te=scen(base,sy,256,reg=='shift');a=tr@f.T;v=va@f.T;full=np.vstack([a,v]);t=te@f.T
    # Validation objective fixed at 50% expected gain, 50% lower tail. The same utility is reported for every policy.
    candidates=[int(np.argmax(objective(a,e))) for e in etas];j=int(np.argmax(objective(v,.5)[candidates]));eta=float(etas[j]);picks={'adaptive':int(np.argmax(objective(full,eta))),'mean_exact':int(np.argmax(full.mean(0))),'maximin':int(np.argmax(full.min(0))),'minimax_regret':int(np.argmin((full.max(1)[:,None]-full).max(0))),'fixed_CVaR50':int(np.argmax(objective(full,.5))),'fixed_CVaR100':int(np.argmax(objective(full,1))),'no_action':0}
    for method,k in picks.items():
      x=f[k,:M];assert np.all(c@x<=b);g=t[:,k];r=t.max(1)-g;rows.append(dict(regime=reg,instance=i,method=method,eta=eta if method=='adaptive' else np.nan,mask=''.join(map(str,x)),mean_gain=g.mean(),tail10=tail(g),utility50=objective(g,.5),negative_rate=(g<0).mean(),regret=r.mean(),regret90=np.quantile(r,.9),feasible=True))
    for suffix,val in [('C',c),('b',b),('train',tr),('validation',va),('test',te)]:inputs[f'{reg}_{i}_{suffix}']=val
D=pd.DataFrame(rows);D.to_csv(O/'synthetic_decisions.csv',index=False,float_format='%.12g');metrics=['mean_gain','tail10','utility50','negative_rate','regret','regret90'];S=D.groupby('method')[metrics].mean();S.to_csv(O/'synthetic_summary.csv',float_format='%.12g');D.groupby(['regime','method'])[metrics].mean().to_csv(O/'synthetic_regimes.csv',float_format='%.12g');np.savez_compressed(O/'synthetic_inputs.npz',**inputs)
# Bootstrap paired, stratified across regimes. Primary metric utility50; Holm not claimed: Bonferroni simultaneous intervals over five active comparators.
rng=np.random.default_rng(35002);out=[];comparators=['mean_exact','maximin','minimax_regret','fixed_CVaR50','fixed_CVaR100']; B=10000
for comp in comparators:
 for m in ['utility50','regret','mean_gain','tail10','negative_rate']:
    d=D.pivot(index=['regime','instance'],columns='method',values=m);z=(d.adaptive-d[comp]).to_numpy().reshape(4,80);boot=np.mean([x[rng.integers(0,80,(B,80))].mean(1) for x in z],axis=0);q=.005 if m=='utility50' else .025;out.append(dict(comparator=comp,metric=m,difference=z.mean(),lo=np.quantile(boot,q),hi=np.quantile(boot,1-q),coverage=1-2*q))
C=pd.DataFrame(out);C.to_csv(O/'synthetic_contrasts.csv',index=False,float_format='%.12g');print(S.to_string());print(C[C.metric=='utility50'].to_string(index=False));print('eta frequencies',D[D.method=='adaptive'].eta.value_counts().sort_index().to_dict())
