import copy,json,unittest
from pathlib import Path
from exact import verify
from more_cli import solve
ROOT=Path(__file__).resolve().parents[1]
class TestValidation(unittest.TestCase):
    def test_cli(self):
        for kind,expected in [('lp','6'),('milp','8'),('qp','0')]:
            with self.subTest(kind=kind):
                r=solve(json.loads((ROOT/'fixtures'/f'{kind}.json').read_text()),'slsqp');self.assertEqual(r['value'],expected);self.assertTrue(r['status'].startswith('certified_'));self.assertEqual(verify(r['record'])['value'],expected)
    def test_infeasible_lp(self):
        r=solve({'kind':'lp','model':{'A':[[1]],'b':[-1],'c':[1]}},'slsqp');self.assertEqual(r['status'],'certified_infeasible')
    def test_all_historical_tampering(self):
        files=sorted((ROOT/'evidence/serial').glob('milp_*.json'))+sorted((ROOT/'evidence/serial').glob('qp_*.json'));self.assertEqual(len(files),49)
        for f in files:
            with self.subTest(file=f.name):
                r=json.loads(f.read_text());verify(r);bad=copy.deepcopy(r)
                if r['kind']=='milp':bad['certificate']['leaves'].pop()
                else:bad['certificate']['z'][0]+=1
                with self.assertRaises(ValueError):verify(bad)
    def test_hashes(self):
        import hashlib
        h=json.loads((ROOT/'evidence/historical_hashes.json').read_text());self.assertEqual(len(h),49)
        for name,d in h.items():
            for mode in ['serial','parallel']:
                self.assertEqual(hashlib.sha256((ROOT/'evidence'/mode/name).read_bytes()).hexdigest(),d)
if __name__=='__main__':unittest.main(verbosity=2)
