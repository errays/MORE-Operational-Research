"""Recompute feasibility, independent portfolio enumeration and test metrics from stored inputs."""
from pathlib import Path
import json, itertools, numpy as np, pandas as pd
p=Path(__file__).resolve().parents[1]/'results'; d=pd.read_csv(p/'simulated_decisions.csv',dtype={'mask':str}); inputs=np.load(p/'synthetic_inputs.npz'); error=0.; n=0
for (reg,i),g in d.groupby(['regime','instance']):
 prefix=f'{reg}_{i}_'; C=inputs[prefix+'C']; b=inputs[prefix+'b']; train=inputs[prefix+'train']; test=inputs[prefix+'test'];
 def encode(x):return np.array(list(x)+[x[j]*x[k] for j in range(8) for k in range(j+1,8)])
 feasible=[encode(x) for x in itertools.product([0,1],repeat=8) if np.all(C@np.array(x)<=b)]; tr=np.column_stack([train@v for v in feasible]); te=np.column_stack([test@v for v in feasible]); oracle=te.max(1)
 for r in g.itertuples():
  x=np.array([int(z) for z in r.mask.zfill(8)]); assert np.all(C@x<=b); v=encode(x); t=train@v; u=test@v; rg=oracle-u
  if r.method=='MORE_maximin':assert abs(t.min()-tr.min(0).max())<1e-9
  if r.method=='mean_exact':assert abs(t.mean()-tr.mean(0).max())<1e-9
  if r.method=='minimax_regret':assert abs((tr.max(1)-t).max()-(tr.max(1)[:,None]-tr).max(0).min())<1e-9
  if r.method=='additive_exact':assert abs((train[:,:8]@x).mean()-max((train[:,:8]@z[:8]).mean() for z in feasible))<1e-9
  if r.method=='no_action':assert not x.any()
  for a,bv in [(u.mean(),r.mean_gain),(np.sort(u)[:13].mean(),r.tail10_gain),((u<0).mean(),r.negative_rate),(rg.mean(),r.mean_regret),(np.quantile(rg,.9),r.p90_regret),(te.mean(0).max()-u.mean(),r.fixed_oracle_gap)]:error=max(error,abs(a-bv));assert abs(a-bv)<1e-8,(a,bv)
  n+=1
out={'verified_decisions':n,'independent_feasibility_checks':n,'maximum_saved_metric_difference':error,'note':'CSV rounded to 12 significant digits; independent recomputation, same underlying generated scenarios; not human replication.'};(p/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
