import json, unittest
from pathlib import Path
from engine import solve
class TestMORE(unittest.TestCase):
 def test_examples(self):
  expected={'01_rh':(.2,.3,.38,.48),'02_sante':(.25,.5,.5,.625),'03_maintenance':(.32,.44,.44,.62),'04_economie':(.48125,.625,.625,.65625),'05_management':(14/60,37/60,37/60,43/60)}
  for name,values in expected.items():
   with self.subTest(name=name):
    r=solve(json.loads(Path('examples',name+'.json').read_text()))
    for k,v in zip(('Q','V0','V_current','V_reference'),values): self.assertAlmostEqual(r[k],v)
    self.assertAlmostEqual(r['conservation_residual'],0)
    self.assertTrue(all(a['potential']<=b['potential']+1e-9 for a,b in zip(r['path_samples'],r['path_samples'][1:])))
 def test_adaptive_static(self):
  m=dict(variables=['x','y'],baseline=[0,0],objectives=[dict(name='output',coeff=[1,1],lower=0,upper=1,sense='max')],A=[[1,0],[0,1]],scenarios=[dict(name='a',rhs=[1,0]),dict(name='b',rhs=[0,1])]); self.assertAlmostEqual(solve(m)['V_current'],1);m['recourse']='static';self.assertAlmostEqual(solve(m)['V_current'],0)
 def test_tiny_discrete_resource(self):
  m=dict(variables=['x'],baseline=[1],objectives=[dict(name='output',coeff=[1],lower=0,upper=2,sense='max')],A=[[1]],rhs=[1],resources=[dict(name='time',limit='0',reference_limit='0.0000000001')],actions=[dict(name='action',relax=[1],use={'time':'0.0000000001'})]);r=solve(m);self.assertEqual(r['current']['mask'],0); self.assertEqual(r['reference']['mask'],1)
 def test_infeasible_baseline(self):
  m=json.loads(Path('examples/02_sante.json').read_text());m['baseline']=[80,20];self.assertRaises(ValueError,solve,m)
 def test_no_resources_no_actions(self):
  m=dict(variables=['x'],baseline=[1],objectives=[dict(name='output',coeff=[1],lower=0,upper=2,sense='max')],A=[[1]],rhs=[2]);r=solve(m);self.assertAlmostEqual(r['V_current'],1);self.assertIsNone(r['RCI_current'])
if __name__=='__main__':unittest.main(verbosity=2)
