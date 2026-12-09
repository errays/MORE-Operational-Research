"""Build test fixture from the filtered 3.5 research archive. No restricted data."""
import sys,json,csv,random
from pathlib import Path
from fractions import Fraction as F
import numpy as np
p=Path(sys.argv[1]);sys.path.insert(0,str(p/'more31/source'));from certify import verify
from bounds import intervals,serial
out={'certificates':[],'bounds':[],'decisions':[]}
for f in sorted((p/'more31/results/certificates').glob('*.json')):
 d=json.loads(f.read_text());out['certificates'].append({'record':d,'expected':verify(d)})
rng=random.Random(36001)
while len(out['bounds'])<1000:
 l=sorted(rng.choices(range(15),k=3));u=sorted([x+rng.randint(0,8) for x in l]);
 if any(a>b for a,b in zip(l,u)) or l[2]<=u[0]:continue
 vals=[F(y-x,z-x) for x in range(l[0],u[0]+1) for y in range(l[1],u[1]+1) for z in range(l[2],u[2]+1) if x<=y<=z]
 if not vals:continue
 q=l[0];L=-1;old=serial(intervals(q,L,*zip(l,u)))['RCI'];out['bounds'].append({'model':{'mode':'bounds','Q':q,'L':L,'lower':l,'upper':u},'expected':[str(min(vals)),str(max(vals))],'old':old})
for version,name,mode in [('3.4','simulated_decisions.csv','decision'),('3.5','synthetic_decisions.csv','adaptive')]:
 d=p/f'research/v{version}/results';arr=np.load(d/'synthetic_inputs.npz');groups={}
 for r in csv.DictReader(open(d/name)):
  key=r['regime']+'_'+r['instance'];groups.setdefault(key,[]).append(r)
 for key,rows in groups.items():
  m={'mode':mode,'actions':[str(i) for i in range(8)],'costs':arr[key+'_C'].tolist(),'budget':arr[key+'_b'].tolist(),'train':arr[key+'_train'].tolist(),'test':arr[key+'_test'].tolist()}
  if mode=='adaptive':m['validation']=arr[key+'_validation'].tolist()
  expected=[]
  keys={'mean_gain':'mean_gain','tail10':'tail10' if mode=='adaptive' else 'tail10_gain','negative_rate':'negative_rate','mean_regret':'regret' if mode=='adaptive' else 'mean_regret','regret90':'regret90' if mode=='adaptive' else 'p90_regret'}
  keys.update({'utility50':'utility50'} if mode=='adaptive' else {'worst_regret':'worst_regret','fixed_oracle_gap':'fixed_oracle_gap'})
  for r in rows:
   expected.append({'method':r['method'],'mask':r['mask'].zfill(8),'eta':float(r['eta']) if r.get('eta') and r['method']=='adaptive' else None,'metrics':{k:float(r[v]) for k,v in keys.items()}})
  out['decisions'].append({'model':m,'expected':expected})
Path(sys.argv[2]).write_text(json.dumps(out,separators=(',',':')))
