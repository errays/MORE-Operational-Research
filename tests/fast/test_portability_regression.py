import unittest,copy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from portable_checks import portable_table_rows,compare_integration

class PortabilityRegression(unittest.TestCase):
    def setUp(self):
        self.rows=[['s',str(i),'1','source'] for i in range(116)]+[['certification','qp_max_abs_difference','6.59e-12','certification.json']]
    def test_only_diagnostic_can_change(self):
        b=copy.deepcopy(self.rows);b[-1][2]='8.24e-12'
        errors,normalized=portable_table_rows(self.rows,b)
        self.assertFalse(errors);self.assertEqual(normalized,self.rows);self.assertNotEqual(b,self.rows)
        b[0][2]='2';self.assertTrue(portable_table_rows(self.rows,b)[0])
    def test_invalid_diagnostic(self):
        for v in ('nan','inf','-1e-12','1e-3'):
            b=copy.deepcopy(self.rows);b[-1][2]=v;self.assertTrue(portable_table_rows(self.rows,b)[0])
    def test_integration(self):
        a={'examples':9,'details':[{'name':'a','V0':.3,'go_error':0.0}]}
        b=copy.deepcopy(a);b['details'][0]['V0']=.30000000000000004
        self.assertFalse(compare_integration(a,b)[0])
        b['details'][0]['V0']=.300001;self.assertTrue(compare_integration(a,b)[0])
        b=copy.deepcopy(a);b['examples']=10;self.assertTrue(compare_integration(a,b)[0])
        b=copy.deepcopy(a);b['details'][0]['name']='b';self.assertTrue(compare_integration(a,b)[0])
