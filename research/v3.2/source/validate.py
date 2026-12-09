"""Exploratory validation; no causal claims; fixed seeds; no data alterations."""
from pathlib import Path
import json, hashlib, itertools, platform, sys
import numpy as np,pandas as pd,scipy,statsmodels
from scipy.optimize import linprog,milp,Bounds,LinearConstraint
from scipy.stats import spearmanr
from statsmodels.datasets import star98
P=Path(__file__).resolve().parents[1];O=P/'results';O.mkdir(exist_ok=True)
def rho(a,b):return float(spearmanr(a,b).statistic) if len(a)>2 and np.ptp(a)>0 and np.ptp(b)>0 else None
def value(X,Y,cap,mask,t):
 X=X[mask];Y=Y[mask]
 if not len(Y):return None
 if t=='FDH':
  ok=np.all(X<=cap+1e-12,axis=1);return float(Y[ok].max()) if ok.any() else None
 r=linprog(-Y,A_ub=(X/cap).T,b_ub=np.ones(len(cap)),A_eq=np.ones((1,len(Y))) if t=='BCC' else None,b_eq=[1] if t=='BCC' else None,bounds=(0,None),method='highs')
 if r.status==2:return None
 if not r.success:raise RuntimeError(r.message)
 return float(-r.fun)
def query(X,Y,i,tr,te,ctx):
 d={'Q':Y[i]}
 for t in ('FDH','BCC','CCR'):
  for label,ref in [('train',tr),('test',te)]:
   a=value(X,Y,X[i],ref&ctx,t);b=value(X,Y,1.2*X[i],ref&ctx,t)
   if a is not None:assert b>=a-1e-8
   d.update({f'{t}_{label}_0':a,f'{t}_{label}_gain':None if a is None else max(0.,b-a),f'{t}_{label}_score':None if a is None or a<=0 or Y[i]>a+1e-10 else Y[i]/a})
 return d
def evaluate(df):
 common=df.dropna(subset=['FDH_test_gain']+[f'{t}_train_{k}' for t in ('FDH','BCC','CCR') for k in ('gain','score')]);out={'n':len(df),'common_n':len(common)}
 for t in ('FDH','BCC','CCR'):
  both=df.dropna(subset=[f'{t}_train_gain',f'{t}_test_gain']);out[t]={'train_support':int(df[f'{t}_train_0'].notna().sum()),'valid_scores':int(df[f'{t}_train_score'].notna().sum()),'own_paired_n':len(both),'own_gain_rho':rho(both[f'{t}_train_gain'],both[f'{t}_test_gain']),'common_gain_rho':rho(common[f'{t}_train_gain'],common.FDH_test_gain),'common_score_rho':rho(common[f'{t}_train_score'],common.FDH_test_gain),'common_gain_mae':float(np.mean(abs(common[f'{t}_train_gain']-common.FDH_test_gain))) if len(common) else None}
 return out
s=star98.load_pandas().data;X=np.c_[1/s.PTRATIO,s.PERSPENK];Y=(s.NABOVE/(s.NABOVE+s.NBELOW)).to_numpy();ctx=s.LOWINC.to_numpy();rng=np.random.default_rng(3201);runs=[]
for k in range(10):
 a,b,c=np.array_split(rng.permutation(len(s)),3);tr=np.isin(np.arange(len(s)),a);te=np.isin(np.arange(len(s)),b);runs.append(evaluate(pd.DataFrame([query(X,Y,i,tr,te,abs(ctx-ctx[i])<=10) for i in c])));print('STAR98',k+1,flush=True)
star={'partitions':runs,'median_common_n':float(np.median([r['common_n'] for r in runs])),'median':{t:{key:float(np.median([r[t][key] for r in runs if r[t][key] is not None])) if any(r[t][key] is not None for r in runs) else None for key in runs[0][t]} for t in ('FDH','BCC','CCR')}}
hpath=Path(sys.argv[1]) if len(sys.argv)>1 else P/'data/healthcare.csv';h=pd.read_csv(hpath);years=h['Année activité'].to_numpy();code=h.Code.to_numpy();X=np.c_[h['Médecins RH'],h[['Infirmiers RH','Sages-femmes RH','Autres profils RH']].sum(axis=1),h['Lits fonctionnels']];raw=h[['Admissions','Consultations spécialisées','Chirurgies']].to_numpy(float);pop=h.Population.to_numpy();assert np.all(X>0) and np.all(raw>=0) and np.all(pop>0);health={}
for exclude in (False,True):
 eligible=(code!='R10') if exclude else np.ones(len(h),bool);tr=(years<=2019)&eligible;te=(years>=2020)&(years<=2021)&eligible;qu=(years>=2022)&eligible;scale=np.median(raw[tr],axis=0)
 for w in ([1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]):
  y=(raw/scale)@w;key=f'exclude_R10={exclude};weights={w}';health[key]=evaluate(pd.DataFrame([query(X,y,i,tr,te,(pop>=pop[i]*.5)&(pop<=pop[i]*2)) for i in np.flatnonzero(qu)]));print('health',key,flush=True)
rng=np.random.default_rng(3202);N=120;m=6;pairs=list(itertools.combinations(range(m),2));masks=np.array(list(itertools.product([0,1],repeat=m)));Z=np.array([masks[:,i]*masks[:,j] for i,j in pairs]).T;rows=[]
for k in range(N):
 dim=2+k%2;C=rng.integers(1,8,(dim,m));b=np.maximum(1,np.floor(C.sum(axis=1)*rng.uniform(.25,.65)).astype(int));a=rng.integers(0,15,m);sy=rng.integers(0,25,len(pairs));vals=masks@a+Z@sy;ok=np.all(masks@C.T<=b,axis=1);opt=int(vals[ok].max());M=np.zeros((dim+3*len(pairs),m+len(pairs)));M[:dim,:m]=C;ub=list(b)
 for l,(i,j) in enumerate(pairs):
  z=m+l;r=dim+3*l;M[r,z]=1;M[r,i]=-1;M[r+1,z]=1;M[r+1,j]=-1;M[r+2,i]=1;M[r+2,j]=1;M[r+2,z]=-1;ub.extend([0,0,1])
 r=milp(-np.r_[a,sy].astype(float),integrality=np.ones(m+len(pairs)),bounds=Bounds(0,1),constraints=LinearConstraint(M,-np.inf,ub),options={'mip_rel_gap':0});assert r.success and abs(-r.fun-opt)<1e-7
 x=np.zeros(m,int)
 def v(x):return int(x@a+sum(q*x[i]*x[j] for q,(i,j) in zip(sy,pairs)))
 while True:
  choices=[]
  for j in range(m):
   if x[j]:continue
   z=x.copy();z[j]=1
   if np.all(C@z<=b):choices.append(((v(z)-v(x))/np.sum(C[:,j]/b),-j,z))
  if not choices:break
  x=max(choices,key=lambda p:p[:2])[2]
 g=v(x);rows.append({'case':k,'resource_dimensions':dim,'exact_optimum':opt,'milp_optimum':float(-r.fun),'greedy':g,'relative_gap':(opt-g)/opt if opt else 0})
d=pd.DataFrame(rows);d.to_csv(O/'synthetic_portfolios.csv',index=False)
from fractions import Fraction as F
rng=np.random.default_rng(3203)
for _ in range(1000):
 L=F(int(rng.integers(-100,0)));q=L+F(int(rng.integers(0,100)));v0=q+F(int(rng.integers(1,100)));v1=v0+F(int(rng.integers(0,100)));v2=v1+F(int(rng.integers(1,100)));a=F(int(rng.integers(1,20)),int(rng.integers(1,20)));b=F(int(rng.integers(-100,100)));assert (q-L)/(v0-L)==(a*q+b-(a*L+b))/(a*v0+b-(a*L+b));assert v2-q==(v0-q)+(v1-v0)+(v2-v1);assert (v1-v0)/(v2-v0)==(a*v1-a*v0)/(a*v2-a*v0)
res={'protocol':'exploratory; no independent researcher replication','versions':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'pandas':pd.__version__,'statsmodels':statsmodels.__version__},'star98':star,'healthcare':{'source_sha256':hashlib.sha256(hpath.read_bytes()).hexdigest(),'rows':len(h),'results':health},'synthetic_portfolios':{'n':N,'max_milp_difference':float(abs(d.exact_optimum-d.milp_optimum).max()),'greedy_suboptimal':int((d.greedy<d.exact_optimum).sum()),'greedy_mean_relative_gap':float(d.relative_gap.mean()),'greedy_max_relative_gap':float(d.relative_gap.max())},'exact_rational_property_tests':1000,'limitations':['FDH validation target favors FDH; own-target correlations not directly comparable','CCR on ratio/weighted output sensitivity only','No causal intervention outcomes','Repeated splits overlap; descriptive medians only','Moroccan panel not independently provenance-verified here; repeated regions; no quality or costs','No universal superiority']};(O/'validation.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n');print(json.dumps({'star':star['median'],'health':next(iter(health.values())),'synthetic':res['synthetic_portfolios']},indent=2),flush=True)
