import unittest,json,itertools
from pathlib import Path
import numpy as np
from engine import solve
from finite_engine import solve_finite
P=Path(__file__).parent
class Universal(unittest.TestCase):
 def test_binary_exact(self):
  for name in ('06_assignment','07_scheduling'):
   m=json.loads((P/'examples'/f'{name}.json').read_text());m['resource_grid']=True;r=solve(m)
   o=m['objectives'][0];a=np.array(m['A']);b=np.array(m['rhs']);c=np.array(o['coeff']);x0=np.array(m['baseline']);sgn=1 if o['sense']=='max' else -1
   for k,limit in [('V_current','limit'),('V_reference','reference_limit')]:
    vals=[]
    for t in itertools.product((0,1),repeat=len(c)):
     x=np.array(t); f=c@x
     if np.all(a@x<=b) and sgn*(f-c@x0)>=0 and all(np.dot(g['coeff'],x)<=g[limit] for g in m['resources']):vals.append((f-o['lower'])/(o['upper']-o['lower']) if sgn==1 else (o['upper']-f)/(o['upper']-o['lower']))
    self.assertAlmostEqual(r[k],max(vals));self.assertEqual(r['max_reported_mip_gap'],0)
 def test_integer_health(self):
  m=json.loads((P/'examples'/'08_health_integer.json').read_text());r=solve(m)
  self.assertAlmostEqual(r['V_current'],.5);self.assertAlmostEqual(r['V_reference'],.625)
  for k in ('current','reference'):
   self.assertTrue(all(x==round(x) for t in r[k]['targets'] for x in t['decision'].values()))
 def test_fractional_baseline_rejected(self):
  m=json.loads((P/'examples'/'06_assignment.json').read_text());m['baseline']=[.5]*4;self.assertRaises(ValueError,solve,m)
 def test_grid_front(self):
  m=json.loads((P/'examples'/'02_sante.json').read_text());m['resource_grid']=True;r=solve(m)
  self.assertEqual(len(r['grid']),27);self.assertTrue(r['R90_expansion_grid'])
  for a in r['R90_expansion_grid']:
   self.assertGreaterEqual(a['potential']+1e-8,r['V_current']+.9*(r['V_reference']-r['V_current']))
 def test_nonlinear(self):
  def q(mu,a):return [1/(mu-a),mu],[mu]
  args=dict(decisions=list(range(5,13)),scenarios=[3,4],evaluate=q,objectives=[dict(sense='min',lower=0,upper=1,weight=4),dict(sense='min',lower=0,upper=12,weight=1)],resources=[dict(limit=8,reference_limit=12)],baseline=5)
  r=solve_finite(**args,nondegradation=False)
  self.assertEqual(r['current']['targets'][0]['decision'],8);self.assertEqual(r['reference']['targets'][0]['decision'],11)
  self.assertAlmostEqual(r['V_current'],.8*(1-1/4)+.2*(1-8/12))
  t=solve_finite(**args);self.assertAlmostEqual(t['Q'],t['V_reference'])
 def test_finite_static_adaptive(self):
  def f(d,s):return [int(d==s)],[]
  a=dict(decisions=[0,1],scenarios=[0,1],evaluate=f,objectives=[dict(sense='max',lower=0,upper=1)],resources=[],baseline=0,nondegradation=False)
  self.assertEqual(solve_finite(**a)['V_current'],0);self.assertEqual(solve_finite(**a,mode='adaptive')['V_current'],1)
if __name__=='__main__':unittest.main()
