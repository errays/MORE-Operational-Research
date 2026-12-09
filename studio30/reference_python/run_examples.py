import json, copy
from pathlib import Path
from engine import solve
from finite_engine import solve_finite
P=Path(__file__).parent

def obj(name,coeff,lo,hi,sense='max',weight=1):return dict(name=name,coeff=coeff,lower=lo,upper=hi,sense=sense,weight=weight)
def run():
    models={p.stem:json.loads(p.read_text()) for p in sorted((P/'examples').glob('*.json'))}
    out={}
    for k,m in models.items():
        m['resource_grid']=True; out[k]=solve(m)
        (P/'results'/f'{k}.json').write_text(json.dumps(out[k],ensure_ascii=False,indent=2,allow_nan=False))
    # Queue with configurable processing speed, nonlinear mean time in system 1/(mu-lambda).
    def queue(mu,arrival):
        if mu<=arrival:return None
        return [1/(mu-arrival),mu],[mu]
    args=dict(decisions=list(range(5,13)),scenarios=[3,4],evaluate=queue,objectives=[dict(name='delay',sense='min',lower=0,upper=1,weight=4),dict(name='speed',sense='min',lower=0,upper=12,weight=1)],resources=[dict(limit=8,reference_limit=12)],baseline=5,nondegradation=False)
    out['09_queue_nonlinear']=solve_finite(**args)
    (P/'results'/'09_queue_nonlinear.json').write_text(json.dumps(out['09_queue_nonlinear'],indent=2))
    summary={k:{f:v.get(f) for f in ('backend','Q','V0','V_current','V_reference','MOEI','lp_calls','evaluations','max_reported_mip_gap','R90_expansion_grid')} for k,v in out.items()}
    (P/'results'/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)); print(json.dumps(summary,ensure_ascii=False,indent=2))
    return out
if __name__=='__main__':run()
