"""Autonomous synthetic analogue, not calibrated to confidential data or a causal study."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import spearmanr
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(3101);n=303;low=rng.uniform(5,85,n);h=rng.uniform(.035,.08,n);f=rng.uniform(3,12,n);prob=np.clip(.45+3*h+.015*f-.003*low+rng.normal(0,.045,n),.05,.95);pop=rng.integers(60,400,n);above=rng.binomial(pop,prob);q=above/pop
pd.DataFrame({'id':np.arange(1,n+1),'LOWINC':low,'PTRATIO':1/h,'PERSPENK':f,'NABOVE':above,'NBELOW':pop-above}).to_csv(a.output/'synthetic_education.csv',index=False)
def peer(i,ref,band,dh,df):
    idx=ref[(abs(low[ref]-low[i])<=band)&(h[ref]<=h[i]*(1+dh))&(f[ref]<=f[i]*(1+df))];return float(q[idx].max()) if len(idx) else None
rows=[]
for seed in range(3101,3121):
    A,B,Q=np.array_split(np.random.default_rng(seed).permutation(n),3)
    for band in [5,10,20]:
        for i in Q:
            t=[peer(i,A,band,*d) for d in [(0,0),(.2,0),(0,.2),(.2,.2)]];b=[peer(i,B,band,*d) for d in [(0,0),(.2,.2)]]
            if t[0] is not None and not (t[3]>=max(t[1:3])>=t[0]):raise ValueError('nonmonotone expansion')
            if t[0] is not None and b[0] is not None:rows.append({'seed':seed,'id':int(i)+1,'band':band,'train_baseline':t[0],'gain':t[3]-t[0],'test_gain':b[1]-b[0],'interaction':t[3]-t[1]-t[2]+t[0],'score':q[i]/t[0] if 0<t[0] and q[i]<=t[0] else None})
d=pd.DataFrame(rows);d.to_csv(a.output/'synthetic_education_results.csv',index=False)
# Independent plant analogue with 21 ordered observations, no real process inferred.
air=rng.integers(50,85,21);temp=rng.integers(18,30,21);acid=rng.integers(80,90,21);loss=np.maximum(0,.4*air+.6*temp-.35*acid+rng.normal(0,2,21));pd.DataFrame({'day':np.arange(1,22),'AIRFLOW':air,'WATERTEMP':temp,'ACIDCONC':acid,'STACKLOSS':loss}).to_csv(a.output/'synthetic_plant.csv',index=False)
plant=[]
for mode in ['leave_one_out','chronological']:
    for i in range(21):
        if mode=='chronological' and i<14:continue
        ref=np.arange(14) if mode=='chronological' else np.delete(np.arange(21),i)
        vals=[]
        for cool,band in [(0,2),(2,2),(0,4),(2,4)]:
            ids=ref[(air[ref]>=air[i])&(temp[ref]>=temp[i]-cool)&(abs(acid[ref]-acid[i])<=band)];vals.append(float(loss[ids].min()) if len(ids) else None)
        if vals[0] is not None and not vals[3]<=min(vals[1:3])<=vals[0]:raise ValueError('nonmonotone plant expansion')
        plant.append({'mode':mode,'day':i+1,'baseline':vals[0],'expanded':vals[3],'gain':None if vals[0] is None else vals[0]-vals[3]})
pd.DataFrame(plant).to_csv(a.output/'synthetic_plant_results.csv',index=False)
report={'provenance':'fully synthetic; dimensions only, not empirical calibration','education_n':303,'plant_n':21,'education_repeats':20,'query_count':6060,'paired_supported':len(d),'plant_queries':len(plant),'bands':{str(b):{'support':int(len(g)),'mean_gain':float(g.gain.mean()),'rho':float(spearmanr(g.gain,g.test_gain).statistic)} for b,g in d.groupby('band')}};(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(report)
