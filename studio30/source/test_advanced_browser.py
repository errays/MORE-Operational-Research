from pathlib import Path
from playwright.sync_api import sync_playwright
import json,shutil
P=Path(__file__).resolve().parents[1]; checks=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1360,'height':920},accept_downloads=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((P/'web/MORE_Studio_3.0.html').read_text());page.wait_for_selector('#aRun');page.screenshot(path=str(P/'web/advanced_preview.png'))
    for f in sorted((P/'advanced_examples').glob('*.json')):
        page.select_option('#aExamples',f.stem);page.click('#aRun');page.wait_for_selector('#aResults',timeout=60000);r=json.loads(page.locator('#aOutput').text_content());ref=json.loads((P/'results/advanced'/f'{f.stem}_js.json').read_text());assert r==ref,(f,r.keys(),ref.keys());checks.append(f'{f.stem}: browser equals Node')
        if f.stem=='12_pareto_lp':page.locator('#aResults').screenshot(path=str(P/'web/advanced_pareto.png'))
    with page.expect_download() as d:page.click('#aExport')
    assert d.value.suggested_filename=='MORE30_result.json';checks.append('Export JSON')
    page.select_option('#aExamples','17_arena');fixture=P/'advanced_examples'/'arena_synthetic.csv';page.set_input_files('#aCSV',str(fixture));page.wait_for_function("document.querySelector('#aStatus').textContent.includes('prêt')");page.click('#aRun');page.wait_for_selector('#aResults');assert json.loads(page.locator('#aOutput').text_content())['selected']=='B';checks.append('Arena-format CSV import')
    page.click('#lang');assert page.locator('#aRun').inner_text()=='Run module';checks.append('Language switch')
    page.click('#uTab');page.click('#uRun');page.wait_for_selector('#uResults',timeout=60000);assert abs(json.loads(page.locator('#uJsonOut').text_content())['V_current']-.5)<1e-8;checks.append('Previous universal engine')
    page.click('#lTab');page.click('#run');page.wait_for_selector('#results');checks.append('Legacy mode retained')
    page.click('#aTab');page.locator('#aModel').fill('{invalid');page.click('#aRun');assert page.locator('#aStatus').get_attribute('class')=='status bad';checks.append('Malformed model rejected')
    assert not errors,errors;browser.close()
(P/'results/advanced/browser_validation.json').write_text(json.dumps({'checks':checks,'page_errors':errors},indent=2));print('\n'.join(checks))
