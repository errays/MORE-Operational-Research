"""Sensitivity: equally sized independent reference and validation catalogues, STAR98."""
from pathlib import Path
import numpy as np,pandas as pd,json
from scipy.stats import spearmanr
P=Path(__file__).resolve().parents[1];s=pd.read_csv(P/'data/star98.csv'); q=s.NABOVE.to_numpy()/(s.NABOVE+s.NBELOW).to_numpy();h=1/s.PTRATIO.to_numpy();f=s.PERSPENK.to_numpy();l=s.LOWINC.to_numpy(); n=len(s)
# Three disjoint sets per repeat; query set never used as a peer in either catalogue.
rows=[]
for seed in range(3101,3121):
    perm=np.random.default_rng(seed).permutation(n); A,B,Q=np.array_split(perm,3);assert len(A)==len(B)==len(Q)==101
    data=[]
    for i in Q:
        vals=[]
        for ref in (A,B):
            ok=np.abs(l[ref]-l[i])<=10
            p=ref[ok&(h[ref]<=h[i])&(f[ref]<=f[i])]; e=ref[ok&(h[ref]<=1.2*h[i])&(f[ref]<=1.2*f[i])]
            vals.append((q[p].max(),q[e].max()) if len(p) else (None,None))
        (a,b),(c,d)=vals
        if a is not None and c is not None:data.append((a,b,c,d,q[i]))
    x=np.array(data);g=x[:,1]-x[:,0];t=x[:,3]-x[:,2];valid=x[:,4]<=x[:,0]; rho=lambda a,b:float(spearmanr(a,b).statistic) if len(a)>2 and np.ptp(a)>0 and np.ptp(b)>0 else None
    rows.append({'seed':seed,'query':len(Q),'support_both':len(x),'valid_score':int(valid.sum()),'rho_recovery':rho(g,t),'rho_score_test_gain':rho(x[valid,4]/x[valid,0],t[valid]),'rho_recovery_valid':rho(g[valid],t[valid]),'mae':float(np.abs(g-t).mean()),'baseline_diff':float((x[:,0]-x[:,2]).mean())})
d=pd.DataFrame(rows);d.to_csv(P/'results/star98_balanced_sensitivity.csv',index=False);summary={k:{'median':float(d[k].median()),'min':float(d[k].min()),'max':float(d[k].max())} for k in ['support_both','valid_score','rho_recovery','rho_score_test_gain','rho_recovery_valid','mae','baseline_diff']};(P/'results/star98_balanced_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
