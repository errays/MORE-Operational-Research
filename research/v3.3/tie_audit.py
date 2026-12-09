"""Investigate largest primal/dual rank discrepancy, on STAR98 split index 2."""
import numpy as np,pandas as pd,json
from scipy.optimize import linprog
from scipy.stats import spearmanr
from statsmodels.datasets import star98
from independent_audit import frontier
from pathlib import Path
s=star98.load_pandas().data;X=np.c_[1/s.PTRATIO,s.PERSPENK];Y=(s.NABOVE/(s.NABOVE+s.NBELOW)).to_numpy();ctx=s.LOWINC.to_numpy();rng=np.random.default_rng(3201)
for _ in range(3):a,b,c=np.array_split(rng.permutation(len(s)),3)
def primal(X,Y,cap,kind):
 if kind=='FDH':return frontier(X,Y,cap,kind)
 if not len(Y):return None
 r=linprog(-Y,A_ub=(X/cap).T,b_ub=np.ones(len(cap)),A_eq=np.ones((1,len(Y))) if kind=='BCC' else None,b_eq=[1] if kind=='BCC' else None,bounds=(0,None),method='highs')
 if r.status==2:return None
 assert r.success;return float(-r.fun)
rows=[];err=[]
for i in c:
 tr=a[abs(ctx[a]-ctx[i])<=10];te=b[abs(ctx[b]-ctx[i])<=10];row={}
 for k in ('FDH','BCC','CCR'):
  pa=primal(X[tr],Y[tr],X[i],k);pb=primal(X[tr],Y[tr],1.2*X[i],k);da=frontier(X[tr],Y[tr],X[i],k);db=frontier(X[tr],Y[tr],1.2*X[i],k)
  assert (pa is None)==(da is None)
  if pa is not None:err.extend([abs(pa-da),abs(pb-db)])
  row[k+'_score']=None if pa is None or pa<=0 or Y[i]>pa+1e-10 else Y[i]/pa
  if k=='BCC':row.update(p=None if pa is None else max(0,pb-pa),d=None if da is None else max(0,db-da))
 ta=frontier(X[te],Y[te],X[i],'FDH');tb=frontier(X[te],Y[te],1.2*X[i],'FDH');row['target']=None if ta is None else max(0,tb-ta);rows.append(row)
d=pd.DataFrame(rows).dropna();r=lambda x,y:float(spearmanr(x,y).statistic);res={'n':len(d),'max_potential_difference':max(err),'max_gain_difference':float(abs(d.p-d.d).max()),'raw_primal_rho':r(d.p,d.target),'raw_dual_rho':r(d.d,d.target),'round_10_primal_rho':r(d.p.round(10),d.target.round(10)),'round_10_dual_rho':r(d.d.round(10),d.target.round(10)),'rounded_gains_identical':bool(np.array_equal(d.p.round(10),d.d.round(10)))};print(json.dumps(res,indent=2));Path('tie_audit.json').write_text(json.dumps(res,indent=2)+'\n')
