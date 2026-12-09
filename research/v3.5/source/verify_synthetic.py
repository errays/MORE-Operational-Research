"""Recalculate saved metrics without importing the generator or its functions."""
from pathlib import Path
import itertools,json,numpy as np,pandas as pd
O=Path(__file__).resolve().parents[1]/'results';a=np.load(O/'synthetic_inputs.npz');d=pd.read_csv(O/'synthetic_decisions.csv',dtype={'mask':str});bits=np.array(list(itertools.product([0,1],repeat=8)));pairs=list(itertools.combinations(range(8),2));z=np.column_stack([bits]+[bits[:,i]*bits[:,j] for i,j in pairs]);error=0;checked=0;policy_checks=0
# Independent exact discrete lower tail: 10x scaled probability, one fractional observation if needed.
def low(x):
 n=len(x);k,r=divmod(n,10);s=np.sort(x,axis=0);return (10*s[:k].sum(axis=0)+r*s[k])/n
for (reg,i),g in d.groupby(['regime','instance']):
 p=f'{reg}_{i}_';C=a[p+'C'];b=a[p+'b'];f=z[np.all(bits@C.T<=b,axis=1)]; tr=a[p+'train']@f.T;va=a[p+'validation']@f.T;full=np.concatenate([tr,va]);test=a[p+'test']@f.T;oracle=test.max(1)
 # Verify all candidates independently; tie-break on first maximum.
 eta=np.linspace(0,1,11);choices=[np.argmax(tr.mean(0)*(1-e)+low(tr)*e) for e in eta];e=eta[np.argmax((va.mean(0)+low(va))[choices])];mu=full.mean(0);l=low(full);expected={'adaptive':np.argmax((1-e)*mu+e*l),'mean_exact':np.argmax(mu),'maximin':np.argmax(full.min(0)),'minimax_regret':np.argmin(np.max(full.max(1)[:,None]-full,axis=0)),'fixed_CVaR50':np.argmax(mu+l),'fixed_CVaR100':np.argmax(l),'no_action':0}
 for row in g.itertuples():
  x=np.array(list(map(int,row.mask)));assert np.all(C@x<=b);j=np.flatnonzero(np.all(f[:,:8]==x,axis=1));assert len(j)==1;j=j[0];assert j==expected[row.method],(reg,i,row.method,j,expected[row.method]);policy_checks+=1
  if row.method=='adaptive':assert abs(row.eta-e)<1e-10
  y=test[:,j];rr=oracle-y;metrics={'mean_gain':y.mean(),'tail10':low(y),'utility50':(y.mean()+low(y))/2,'negative_rate':np.mean(y<0),'regret':rr.mean(),'regret90':np.quantile(rr,.9)}
  for k,v in metrics.items():error=max(error,abs(v-getattr(row,k)));assert np.isclose(v,getattr(row,k),atol=1e-9,rtol=1e-10)
  checked+=1
report={'instances':int(d.groupby(['regime','instance']).ngroups),'decisions_checked':checked,'selection_checks':policy_checks,'feasible':True,'maximum_absolute_metric_error':error,'status':'PASS'};(O/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
