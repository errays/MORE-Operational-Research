"""External observational benchmarks. No causal intervention claims."""
from pathlib import Path
import json
import numpy as np,pandas as pd,statsmodels,statsmodels.datasets as ds
from scipy.stats import spearmanr
P=Path(__file__).resolve().parents[1];D=P/'data';O=P/'results';D.mkdir(exist_ok=True)
# Source package, unchanged numerical values. Derived variables only in analysis.
s=ds.star98.load_pandas().data.copy();s.insert(0,'id',np.arange(1,len(s)+1));s.to_csv(D/'star98.csv',index=False)
a=ds.stackloss.load_pandas().data.copy();a.insert(0,'day',np.arange(1,len(a)+1));a.to_csv(D/'stackloss.csv',index=False)
assert len(s)==303 and len(a)==21
assert (s[['PTRATIO','PERSPENK']]>0).all().all() and ((s.NABOVE+s.NBELOW)>0).all()
s['Q']=s.NABOVE/(s.NABOVE+s.NBELOW);s['staff']=1/s.PTRATIO
rng=np.random.default_rng(3101); fold=np.zeros(len(s),int)
for j,ids in enumerate(np.array_split(rng.permutation(len(s)),5)):fold[ids]=j
s['fold']=fold

def corr(x,y):
    x=np.asarray(x);y=np.asarray(y);return None if len(x)<3 or np.ptp(x)==0 or np.ptp(y)==0 else float(spearmanr(x,y).statistic)

def env_star(q,ref,staff,spend,band):
    d=ref[(abs(ref.LOWINC-q.LOWINC)<=band)&(ref.staff<=q.staff*(1+staff)+1e-12)&(ref.PERSPENK<=q.PERSPENK*(1+spend)+1e-12)]
    if d.empty:return None,0,None
    r=d.sort_values(['Q','id'],ascending=[False,True]).iloc[0];return float(r.Q),len(d),int(r.id)

def eval_star(band):
    rows=[]
    for _,q in s.iterrows():
        tr=s[s.fold!=q.fold];te=s[(s.fold==q.fold)&(s.id!=q.id)]
        r={'id':int(q.id),'fold':int(q.fold),'Q':float(q.Q),'band':band}
        for name,ref in [('train',tr),('test',te)]:
            for key,staff,spend in [('0',0,0),('H',.2,0),('F',0,.2),('HF',.2,.2)]:
                v,n,peer=env_star(q,ref,staff,spend,band);r.update({name+'_'+key:v,name+'_n'+key:n,name+'_peer'+key:peer})
        # Independent benchmark on the training catalogue; no inclusion of query.
        v=r['train_0'];full=r['train_HF'];r['above_frontier']=None if v is None else bool(q.Q>v+1e-12)
        r['MOEI']=q.Q/v if v is not None and 0<v and q.Q<=v+1e-12 else None
        r['gain']=None if v is None else full-v
        r['MII']=None if v is None else full-r['train_H']-r['train_F']+v
        r['test_gain']=None if r['test_0'] is None else r['test_HF']-r['test_0']
        if v is not None:assert full+1e-12>=max(r['train_H'],r['train_F'])>=v-1e-12
        rows.append(r)
    df=pd.DataFrame(rows);d=df[df.train_0.notna()];e=d[d.test_0.notna()];valid=d[d.MOEI.notna()];enough=d[d.train_n0>=5]
    return df,{'n':len(df),'train_support':len(d),'train_support_ge5':len(enough),'test_support_both':len(e),'above_train':int(d.above_frontier.sum()),'above_train_ge5':int(enough.above_frontier.sum()),'valid_score':len(valid),'mean_score':float(valid.MOEI.mean()),'mean_gain':float(d.gain.mean()),'positive_gain':int((d.gain>1e-12).sum()),'mean_staff_only_gain':float((d.train_H-d.train_0).mean()),'mean_spending_only_gain':float((d.train_F-d.train_0).mean()),'MII_positive':int((d.MII>1e-12).sum()),'MII_negative':int((d.MII< -1e-12).sum()),'MII_zero':int((d.MII.abs()<=1e-12).sum()),'rho_score_gain':corr(valid.MOEI,valid.gain),'rho_train_test_gain':corr(e.gain,e.test_gain),'mean_test_gain_paired':float(e.test_gain.mean()),'mean_train_gain_paired':float(e.gain.mean()),'mae_gain':float((e.gain-e.test_gain).abs().mean()),'mean_train_optimism_baseline':float((e.train_0-e.test_0).mean())}
summary={}
for band in [5,10,20]:
    df,v=eval_star(band);summary[str(band)]=v
    if band==10:df.to_csv(O/'star98_holdout.csv',index=False)

# Plant: use actual observed loss; compare only records at least as high in airflow (rate proxy),
# acid concentration within +/-2 (then +/-4), and cooling water not colder than observed (then -2).
# These are admissible-reference restrictions, not a physical process simulator or feasible interventions.
def env_plant(q,ref,cool,acid):
    d=ref[(ref.AIRFLOW>=q.AIRFLOW)&(ref.WATERTEMP>=q.WATERTEMP-cool)&(abs(ref.ACIDCONC-q.ACIDCONC)<=acid)]
    if d.empty:return None,0,None
    r=d.sort_values(['STACKLOSS','day']).iloc[0];return float(r.STACKLOSS),len(d),int(r.day)
def plant_eval(mode):
    rows=[]
    for _,q in a.iterrows():
        if mode=='chronological' and q.day<=14:continue
        ref=a[a.day<15] if mode=='chronological' else a[a.day!=q.day]
        r={'day':int(q.day),'observed_loss':float(q.STACKLOSS)}
        for k,c,h in [('0',0,2),('C',2,2),('A',0,4),('CA',2,4)]:
            v,n,peer=env_plant(q,ref,c,h);r.update({'loss_'+k:v,'n_'+k:n,'peer_'+k:peer})
        b,f=r['loss_0'],r['loss_CA'];r['gain']=None if b is None else b-f
        r['observed_better_than_reference']=None if b is None else bool(q.STACKLOSS<b)
        r['MOEI']=None if b is None or q.STACKLOSS<b else float((50-q.STACKLOSS)/(50-b))
        if b is not None:assert f<=min(r['loss_C'],r['loss_A'])<=b
        rows.append(r)
    df=pd.DataFrame(rows);df.to_csv(O/('stackloss_'+mode+'.csv'),index=False);d=df[df.loss_0.notna()]
    return {'n':len(df),'support':len(d),'observed_better_than_reference':int(d.observed_better_than_reference.sum()),'valid_score':int(d.MOEI.notna().sum()),'positive_gain':int((d.gain>0).sum()),'mean_gain':float(d.gain.mean()) if len(d) else None,'mean_score':float(d.MOEI.mean()) if d.MOEI.notna().any() else None,'median_peer_count':float(d.n_0.median()) if len(d) else None}
res={'source':{'statsmodels':statsmodels.__version__,'star98':'https://www.statsmodels.org/stable/datasets/generated/star98.html','stackloss':'https://www.statsmodels.org/stable/datasets/generated/stackloss.html'},'star98':summary,'stackloss':{mode:plant_eval(mode) for mode in ['leave_one_out','chronological']},'limitations':['observational benchmark only','resource expansions enlarge empirical peer set, not observed effects of interventions','star98 random folds not independent organizations or temporal forecast; peer matching on LOWINC only','sample sizes of reference and validation folds differ','stackloss chronological order assumed as provided, only seven test days','no empirical causal effects estimated']}
(O/'empirical.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n');print(json.dumps(res,indent=2,allow_nan=False))
