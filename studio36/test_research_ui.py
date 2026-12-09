from pathlib import Path
from playwright.sync_api import sync_playwright
import json
p=Path(__file__).resolve().parent
out=[];errors=[]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((p/'launcher/studio.html').read_text());page.wait_for_selector('#researchApp');
 for mode in ['recovery','finite_profile','bounds','certificate','decision','adaptive']:
  page.select_option('#mrSelect',mode);page.click('#mrRun');page.wait_for_selector('#mrResults',timeout=30000);r=json.loads(page.locator('#mrOutput').text_content());assert r
  if mode=='certificate':assert r['value']=='6'
  if mode in ['decision','adaptive']:assert len(r['rows'])==(6 if mode=='decision' else 7)
  if mode=='bounds':assert r['RCI_3_3']==['1/8','5/6'] # expected (105-100)/(140-100), (120-95)/(125-95)
  with page.expect_download() as d:page.click('#mrExport')
  assert json.loads(Path(d.value.path()).read_text())['model']['mode']==mode
  out.append({'module':mode,'run_and_json_export':'passed'})
 page.select_option('#mrSelect','adaptive');page.fill('#mrModel','{}');page.click('#mrRun');page.wait_for_function("document.getElementById('mrRun').disabled===false");assert not page.locator('#mrResults').is_visible();assert page.locator('#mrExport').is_disabled();out.append({'invalid_input':'rejected'})
 page.click('#lTab');assert not page.locator('#researchApp').is_visible();page.click('#mrTab');assert page.locator('#researchApp').is_visible();page.click('#lang');assert page.locator('html').get_attribute('lang')=='en';out.append({'navigation_language':'passed'});b.close()
assert not errors,errors
(p.parent/'RESEARCH_UI_TESTS.json').write_text(json.dumps({'tests':out,'page_errors':errors},indent=2));print(out)
