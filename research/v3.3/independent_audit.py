"""New verification logic; no import of the MORE optimization/certification code.
Usage: python independent_audit.py github_ready.zip healthcare.csv v32_validation.json
Outputs aggregates only, never redistributes restricted raw data.
"""
import sys,json,zipfile,itertools,copy,hashlib
from fractions import Fraction as F
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import linprog
from scipy.stats import spearmanr
from statsmodels.datasets import star98
P=Path(__file__).resolve().parent

def require(cond):
 if not cond: raise ValueError('invalid witness')
def dot(a,b):
 require(len(a)==len(b));return sum((F(str(i))*F(str(j)) for i,j in zip(a,b)),F(0))
def verify(d):
 m=d['model'];w=d['certificate']
 if d['kind']=='milp':
  allz=set(itertools.product((0,1),repeat=len(m['e']))); seen=set();vals=[];bad=0
  for leaf in w['leaves']:
   z=tuple(leaf['z']);require(z in allz and z not in seen);seen.add(z)
   b=[F(str(b))-dot(row,z) for row,b in zip(m['D'],m['b'])];A=m['A'];c=m['c'];v=leaf['witness'];y=list(map(F,v['y']));require(len(y)==len(b) and min(y)>=0)
   dy=[dot(col,y) for col in zip(*A)]
   if v['status']=='infeasible':
    require(min(dy)>=0 and dot(b,y)<0);bad+=1
   else:
    require(v['status']=='optimal');x=list(map(F,v['x']));require(len(x)==len(c) and min(x)>=0)
    slack=[bi-dot(row,x) for row,bi in zip(A,b)];reduced=[j-F(str(k)) for j,k in zip(dy,c)]
    require(min(slack)>=0 and min(reduced)>=0 and dot(slack,y)==0 and dot(reduced,x)==0)
    require(dot(c,x)==dot(b,y));vals.append(dot(c,x)+dot(m['e'],z))
  require(seen==allz);return {'kind':'milp','status':'optimal' if vals else 'infeasible','value':str(max(vals)) if vals else None,'leaves':len(seen),'farkas':bad}
 if d['kind']=='qp':
  x,y,z=[list(map(F,w[k])) for k in ('x','y','z')];require(len(x)==len(z)==len(m['q']) and len(y)==len(m['b']) and min(x+y+z)>=0)
  err=[dot(row,x)-F(str(di)) for row,di in zip(m['R'],m['d'])];slack=[F(str(b))-dot(row,x) for row,b in zip(m['A'],m['b'])];require(min(slack)>=0 and dot(slack,y)==0 and dot(x,z)==0)
  grad=[dot(col,err)+F(str(q))+dot(ac,y)-zi for col,q,ac,zi in zip(zip(*m['R']),m['q'],zip(*m['A']),z)];require(all(g==0 for g in grad))
  return {'kind':'qp','status':'optimal','value':str(dot(err,err)/2+dot(m['q'],x))}
 raise ValueError('unknown kind')

def cert_audit(archive):
 with zipfile.ZipFile(archive) as f:
  records={Path(n).name:json.loads(f.read(n)) for n in f.namelist() if '/certificates/' in n and n.endswith('.json')}
 out={k:verify(v) for k,v in records.items()}; rejected=0;attempts=0
 for k,v in records.items():
  d=copy.deepcopy(v)
  if d['kind']=='milp':d['certificate']['leaves'].pop()
  else:d['certificate']['y'][0]=-1
  attempts+=1
  try:verify(d)
  except ValueError:rejected+=1
  else:raise AssertionError('tamper accepted')
 return {'count':len(out),'milp_optimal':sum(v['kind']=='milp' and v['status']=='optimal' for v in out.values()),'milp_infeasible':sum(v['kind']=='milp' and v['status']=='infeasible' for v in out.values()),'qp_optimal':sum(v['kind']=='qp' for v in out.values()),'leaves':sum(v.get('leaves',0) for v in out.values()),'farkas':sum(v.get('farkas',0) for v in out.values()),'tamper_rejected':rejected,'tamper_attempts':attempts,'details':out}

# Dual LP, rather than original primal formulation. Scaling cap to unit RHS
# (dual variables are nonnegative, VRS intercept free).
def frontier(X,Y,cap,kind):
 if not len(Y):return None
 if kind=='FDH':
  vals=[float(y) for x,y in zip(X,Y) if all(a<=b+1e-12 for a,b in zip(x,cap))];return max(vals) if vals else None
 A=X/cap;n=len(cap);vrs=kind=='BCC';M=np.c_[A,np.ones(len(Y))] if vrs else A
 r=linprog(np.ones(n+int(vrs)),A_ub=-M,b_ub=-Y,bounds=[(0,None)]*n+([(None,None)] if vrs else []),method='highs-ipm')
 if r.status==3 and vrs:return None # primal infeasible, dual feasible and unbounded
 if not r.success:raise RuntimeError(r.message)
 return float(r.fun)

def corr(x,y):
 return float(spearmanr(x,y).statistic) if len(x)>2 and np.ptp(x)>1e-10 and np.ptp(y)>1e-10 else None

def eval_split(X,Y,contexts,train,test,queries,match):
 rows=[];above1={k:[0,0] for k in ('FDH','BCC','CCR')}
 for i in queries:
  row={'Q':Y[i]}
  for k in ('FDH','BCC','CCR'):
   for label,ids in [('train',train),('test',test)]:
    sel=ids[match(contexts[ids],contexts[i])];a=frontier(X[sel],Y[sel],X[i],k);b=frontier(X[sel],Y[sel],1.2*X[i],k)
    if a is not None:
     assert b is not None and b>=a-1e-8
     if label=='train':above1[k][0]+=int(a>1+1e-9);above1[k][1]+=int(b>1+1e-9)
    row[k+'_'+label+'_V']=a;row[k+'_'+label+'_G']=None if a is None else max(0,b-a);row[k+'_'+label+'_E']=None if a is None or a<=0 or Y[i]>a+1e-10 else Y[i]/a
  rows.append(row)
 d=pd.DataFrame(rows);ks=('FDH','BCC','CCR');cols=[k+'_train_'+f for k in ks for f in ('E','G')];out={}
 for target in ks:
  y=target+'_test_G';c=d.dropna(subset=cols+[y]);out[target]={'n':len(c),'methods':{k:{'gain_rho':corr(c[k+'_train_G'],c[y]),'score_rho':corr(c[k+'_train_E'],c[y]),'initial_potential_rho':corr(c[k+'_train_V'],c[y]),'observed_output_rho':corr(c.Q,c[y]),'mae':float(np.mean(abs(c[k+'_train_G']-c[y]))) if len(c) else None} for k in ks}}
 # same nine columns plus all target references: identical common sample across targets
 c=d.dropna(subset=cols+[k+'_test_G' for k in ks]);cross={'n':len(c),'matrix':{k:{t:corr(c[k+'_train_G'],c[t+'_test_G']) for t in ks} for k in ks}}
 return {'targets':out,'same_sample_targets':cross,'train_values_above_one':above1}

def med(xs):
 a=[v for v in xs if v is not None];return float(np.median(a)) if a else None

def summarize(runs):
 ks=('FDH','BCC','CCR');return {t:{'median_n':med([r['targets'][t]['n'] for r in runs]),'methods':{k:{metric:med([r['targets'][t]['methods'][k][metric] for r in runs]) for metric in ('gain_rho','score_rho','initial_potential_rho','observed_output_rho','mae')} for k in ks}} for t in ks}

def empirical(health,original):
 s=star98.load_pandas().data;X=np.c_[1/s.PTRATIO,s.PERSPENK];Y=(s.NABOVE/(s.NABOVE+s.NBELOW)).to_numpy();ctx=s.LOWINC.to_numpy();groups={}
 for seed in (3201,887133):
  rng=np.random.default_rng(seed);rs=[]
  for i in range(10):
   a,b,c=np.array_split(rng.permutation(len(s)),3);rs.append(eval_split(X,Y,ctx,a,b,c,lambda x,y:abs(x-y)<=10))
  groups[str(seed)]={'summary':summarize(rs),'runs':rs,'CCR_above_1_current':sum(r['train_values_above_one']['CCR'][0] for r in rs),'CCR_above_1_expanded':sum(r['train_values_above_one']['CCR'][1] for r in rs)}
 orig=json.load(open(original));err=[]
 for i,r in enumerate(groups['3201']['runs']):
  o=orig['star98']['partitions'][i];a=r['targets']['FDH'];assert a['n']==o['common_n']
  for k in ('FDH','BCC','CCR'):
   for new,old in [('gain_rho','common_gain_rho'),('score_rho','common_score_rho'),('mae','common_gain_mae')]:
    u,v=a['methods'][k][new],o[k][old]
    if u is None or v is None:assert u is None and v is None
    else:err.append(abs(u-v))
 h=pd.read_csv(health);yr=h['Année activité'].to_numpy();X=np.c_[h['Médecins RH'],h[['Infirmiers RH','Sages-femmes RH','Autres profils RH']].sum(axis=1),h['Lits fonctionnels']];raw=h[['Admissions','Consultations spécialisées','Chirurgies']].to_numpy(float);pop=h.Population.to_numpy();a=np.flatnonzero(yr<=2019);b=np.flatnonzero((yr>=2020)&(yr<=2021));c=np.flatnonzero(yr>=2022);Y=(raw/np.median(raw[a],axis=0))@np.array([1/3]*3);hr=eval_split(X,Y,pop,a,b,c,lambda x,y:(x>=y*.5)&(x<=y*2));
 return {'star98':groups,'original_partitions_max_abs_difference':max(err),'original_partition_metrics_compared':len(err),'healthcare':hr,'healthcare_sha256':hashlib.sha256(Path(health).read_bytes()).hexdigest()}

# New exact interval construction: tight over the nested interval relaxation,
# not necessarily over the true attainable model-specific joint set.
def sharp_bounds(lo,hi):
 l0,l1,l2=lo;u0,u1,u2=hi
 assert l2>u0 and all(l<=u for l,u in zip(lo,hi))
 return max(0,l1-u0)/(u2-u0),(u1-l0)/(max(l2,u1)-l0)
def bound_audit():
 rng=np.random.default_rng(3310);strict=0;total=1000;w1=w2=F(0)
 for _ in range(total):
  # integer endpoints, so enumerated extrema are actual continuous witnesses.
  lo=sorted(map(F,map(int,rng.integers(0,10,3))));hi=sorted(map(F,map(int,rng.integers(0,10,3))))
  hi=[max(a,b) for a,b in zip(lo,hi)]
  if lo[2]<=hi[0]:lo[2]=hi[0]+1;hi[2]=max(lo[2],hi[2])
  l0,l1,l2=lo;u0,u1,u2=hi
  old=(max(0,l1-u0)/(u2-l0),min(F(1),(u1-l0)/(l2-u0)))
  new=sharp_bounds(lo,hi);vs=[F(b-a,c-a) for a in range(int(l0),int(u0)+1) for b in range(int(l1),int(u1)+1) for c in range(int(l2),int(u2)+1) if a<=b<=c]
  assert new==(min(vs),max(vs)) and old[0]<=new[0]<=new[1]<=old[1]
  strict+=int(new!=old);w1+=old[1]-old[0];w2+=new[1]-new[0]
 return {'cases':total,'strictly_tighter':strict,'old_mean_width':float(w1/total),'new_mean_width':float(w2/total)}
if __name__=='__main__':
 result={'certificates':cert_audit(sys.argv[1]),'bounds':bound_audit(),'empirical':empirical(sys.argv[2],sys.argv[3])};(P/'audit_results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps({'certificates':{k:v for k,v in result['certificates'].items() if k!='details'},'bounds':result['bounds'],'original_difference':result['empirical']['original_partitions_max_abs_difference'],'fresh_star98':result['empirical']['star98']['887133']['summary'],'CCR_above_one':{s:{k:v for k,v in g.items() if 'above' in k} for s,g in result['empirical']['star98'].items()},'health':result['empirical']['healthcare']['targets']},indent=2))
