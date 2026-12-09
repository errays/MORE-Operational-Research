from bounds import intervals,serial
from fractions import Fraction as F
from pathlib import Path
import random,json
rng=random.Random(3105);count=0; undefined=0
for i in range(1000):
    q=F(rng.randrange(0,20),10); L=q-F(rng.randrange(0,10),10)
    a=q+F(rng.randrange(0,10),10);b=a+F(rng.randrange(0,10),10);c=b+F(rng.randrange(0,10),10)
    box=lambda v:[v-F(rng.randrange(0,8),10),v+F(rng.randrange(0,8),10)]
    d=intervals(q,L,box(a),box(b),box(c));truth={'internal_gain':a-q,'recovered_gain':b-a,'residual_gain':c-b,'total_gain':c-q,'MOEI':None if a==L else (q-L)/(a-L),'RCI':None if c==a else (b-a)/(c-a)}
    for k,v in truth.items():
        if d[k] is None:undefined+=1;continue
        assert v is not None and d[k][0]<=v<=d[k][1],(k,v,d[k]);count+=1
try:intervals(1,0,[0,0],[1,1],[2,2]);raise AssertionError('accepted inconsistent')
except ValueError:pass
p=Path(__file__).resolve().parents[1];sample={'q':'2/5','lower_anchor':'0','v0':['1/2','3/5'],'v1':['7/10','4/5'],'v2':['9/10','1']};(p/'data'/'bounds_example.json').write_text(json.dumps(sample,indent=2));r={'synthetic_cases':1000,'interval_containment_checks':count,'undefined_ratio_intervals':undefined,'inconsistent_input_rejected':True,'example':serial(intervals(**sample))};(p/'results'/'bounds_validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
