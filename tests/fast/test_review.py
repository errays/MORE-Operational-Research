import copy, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'more31'/'source')]
from portable_checks import compare, certification_fields, advanced_fields
from certify import verify

class Portable(unittest.TestCase):
    def test_tolerance(self):
        a={'qp':[{'id':1,'slsqp':100.,'difference':1e-9}], 'qp_max_abs_difference':1e-9}
        b=copy.deepcopy(a); b['qp'][0]['slsqp']+=1e-6
        self.assertFalse(compare(a,b,certification_fields)[0])
        b['qp'][0]['id']=2; self.assertTrue(compare(a,b,certification_fields)[0])
    def test_shape_and_nonfinite(self):
        a={'nlp_scipy':[1.,2.]}
        for b in ({'nlp_scipy':[1.]},{'nlp_scipy':[1.,float('nan')]},{'nlp_scipy':[1.,True]},{'nlp_scipy':[1.,3.]},{'nlp_scipy':[1.,2.],'extra':0}):
            self.assertTrue(compare(a,b,advanced_fields)[0])

class Exact(unittest.TestCase):
    def test_lp(self):
        rec={'kind':'lp','model':{'A':[[1]],'b':[2],'c':[1]},'certificate':{'status':'optimal','x':[2],'y':[1]}}
        self.assertEqual(verify(rec)['value'],'2')
        rec['certificate']['x']=[3]
        with self.assertRaises(ValueError): verify(rec)
    def test_infeasible(self):
        rec={'kind':'lp','model':{'A':[[1]],'b':[-1],'c':[1]},'certificate':{'status':'infeasible','y':[1]}}
        self.assertEqual(verify(rec)['status'],'certified_infeasible')
        rec['certificate']['y']=[0]
        with self.assertRaises(ValueError): verify(rec)
    def test_degenerate_qp(self):
        rec={'kind':'qp','model':{'R':[[0,0]],'d':[0],'q':[0,0],'A':[[1,1]],'b':[1]},'certificate':{'x':[0,0],'y':[0],'z':[0,0]}}
        self.assertEqual(verify(rec)['value'],'0')
        rec['certificate']['z'][0]=1
        with self.assertRaises(ValueError): verify(rec)
    def test_milp_missing_leaf(self):
        rec={'kind':'milp','model':{'A':[[1]],'D':[[0]],'b':[1],'c':[1],'e':[0]},'certificate':{'leaves':[{'z':[0],'witness':{'status':'optimal','x':[1],'y':[1]}}]}}
        with self.assertRaises(ValueError): verify(rec)
        rec['certificate']['leaves'].append({'z':[1],'witness':{'status':'optimal','x':[1],'y':[1]}})
        self.assertEqual(verify(rec)['value'],'1')
if __name__=='__main__': unittest.main()
