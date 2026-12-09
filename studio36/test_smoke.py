from playwright.sync_api import sync_playwright
from pathlib import Path
import json, sys, zipfile, re
root=Path(__file__).resolve().parent
original=Path(sys.argv[1]) if len(sys.argv)>1 else None
results=[]; errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content((root/'launcher/studio.html').read_text());page.click('#lTab');page.click('[data-mode=frontier]');page.click('#loadExample');page.click('#run');page.wait_for_selector('#results');res=page.evaluate('result');assert len(res['rows'])==8 and len(res['dynamic'])==4;assert all(x['status']=='ok' for x in res['dynamic']);assert all(not set(x)&{'CCR','BCC','SBM_O','DDF','Malmquist'} for x in res['rows']+res['dynamic']);assert not re.search(r'\b(DEA|Malmquist|SBM|DDF|CCR|BCC)\b',page.locator('body').inner_text());results.append({'test':'MORE frontier and dynamics; classical indicators absent','rows':8,'transitions':4})
 if original:
  old=b.new_page();old.set_content(zipfile.ZipFile(original).read('MORE-Studio-Alternative.html').decode());old.click('#lTab');old.click('[data-mode=dea]');old.click('#loadExample');old.click('#run');old.wait_for_selector('#results');ref=old.evaluate('result');
  for k in ('rows','dynamic'):
   for a,c in zip(res[k],ref[k],strict=True):
    for key,v in a.items(): assert v==c[key],(k,key,v,c[key])
  for k in ('profiles','coalitions','interactions'): assert res[k]==ref[k],k
  results.append({'test':'Regression against original: all retained fields, recovery profiles, coalitions, interactions identical','status':'passed'});old.close()
 page.click('[data-mode=industry]');page.click('#loadExample');page.click('#run');page.wait_for_selector('#results');r=page.evaluate('result');assert r['MOEI']==0.8;results.append({'test':'industrial MORE','MOEI':r['MOEI']})
 page.click('[data-mode=catalog]');page.click('#secondExample');page.click('#run');page.wait_for_selector('#results');assert page.evaluate('result').get('MOEI') is not None;results.append({'test':'synthetic robust catalogue','status':'passed'})
 page.click('#uTab');page.click('#uRun');page.wait_for_selector('#uResults',timeout=30000);results.append({'test':'MORE universal LP/MILP example','status':'passed'})
 page.click('#aTab');page.select_option('#aExamples','18_certificate');page.click('#aRun');page.wait_for_selector('#aResults',timeout=30000);cert=json.loads(page.locator('#aOutput').text_content());results.append({'test':'rational LP certificate','result':cert})
 page.click('#lang');assert page.locator('html').get_attribute('lang')=='en';results.append({'test':'English switch','status':'passed'});b.close()
assert not errors,errors
(root.parent/'SMOKE_TESTS.json').write_text(json.dumps({'tests':results,'page_errors':errors},indent=2,ensure_ascii=False));print(json.dumps(results,ensure_ascii=False))
