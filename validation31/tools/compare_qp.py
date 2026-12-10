"""Compare numeric solvers to exact archived/regenerated objective, never claim OSQP if missing."""
import argparse,json,time,importlib.util
from pathlib import Path
from fractions import Fraction
from more_cli import solve_qp
from exact import verify
p=argparse.ArgumentParser();p.add_argument('--certificates',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--require-osqp',action='store_true');a=p.parse_args()
rows=[];available=importlib.util.find_spec('osqp') is not None
for f in sorted(a.certificates.glob('qp_*.json')):
    rec=json.loads(f.read_text());truth=float(Fraction(verify(rec)['value']));row={'file':f.name,'exact_objective':truth}
    for solver in ['slsqp','osqp']:
        if solver=='osqp' and not available:row[solver]={'status':'not_installed'};continue
        t=time.perf_counter()
        try:
            r=solve_qp(rec['model'],solver);row[solver]={'status':r['status'],'error':abs(r['objective']-truth),'violation':r['max_violation'],'seconds':time.perf_counter()-t}
        except Exception as e:row[solver]={'status':'error','detail':str(e)}
    rows.append(row)
report={'osqp_available':available,'rows':rows,'slsqp_success':sum('error' in x['slsqp'] for x in rows),'osqp_success':sum('error' in x['osqp'] for x in rows)};a.output.write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='rows'});raise SystemExit(1 if len(rows)!=24 or any('error' not in x['slsqp'] for x in rows) or (a.require_osqp and (not available or any('error' not in x['osqp'] or x['osqp']['error']>1e-6 for x in rows))) else 0)
