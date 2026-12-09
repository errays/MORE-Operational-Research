from pathlib import Path
import json,csv
P=Path(__file__).resolve().parents[1];r=json.loads((P/'results/validation.json').read_text());rows=[]
for t,vals in r['star98']['median'].items():
 for k,v in vals.items():rows.append(['STAR98 median',t,k,v])
for case,v in r['healthcare']['results'].items():
 for t in ('FDH','BCC','CCR'):
  for k,x in v[t].items():rows.append([case,t,k,x])
 rows.append([case,'common','n',v['common_n']])
for k,v in r['synthetic_portfolios'].items():rows.append(['synthetic portfolios','enumeration/MILP/greedy',k,v])
rows.append(['theory','rational checks','cases',r['exact_rational_property_tests']])
with (P/'results/article_tables.csv').open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['experiment','technology','metric','value']);w.writerows(rows)
