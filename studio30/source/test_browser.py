from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
P=Path(__file__).resolve().parents[1]
checks=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':920},accept_downloads=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((P/'web/MORE_Studio_2.5.html').read_text());page.wait_for_selector('#uRun');page.screenshot(path=str(P/'web/preview.png'))
    for f in sorted((P/'examples').glob('*.json')):
        page.select_option('#uExamples',f.stem);page.click('#uRun');page.wait_for_selector('#uResults',timeout=30000)
        r=json.loads(page.locator('#uJsonOut').text_content());ref=json.loads((P/'results'/f'{f.stem}_go.json').read_text())
        for k in ('Q','V0','V_current','V_reference'):assert abs(r[k]-ref[k])<1e-8,(f,k)
        checks.append(f'{f.stem}: UI matches Go')
    with page.expect_download() as d:page.click('#uExport')
    assert d.value.suggested_filename=='MORE25_results.json';checks.append('JSON export')
    page.select_option('#uExamples','02_sante');page.click('#uRun');page.wait_for_selector('#uResults');page.screenshot(path=str(P/'web/preview_results.png'),full_page=True)
    # resource edit and rerun
    page.locator('#uEditor .u-resource input').first.fill('42');page.locator('#uEditor .u-resource input').first.press('Tab');page.click('#uRun');page.wait_for_selector('#uResults');assert json.loads(page.locator('#uJsonOut').text_content())['V_current']>=0.5;checks.append('Resource edit and recompute')
    page.click('#lang');assert page.locator('#uRun').inner_text()=='Run MORE';checks.append('Language switch')
    page.click('#lTab');page.click('#run');page.wait_for_selector('#results');assert '0.8' in page.locator('#results').inner_text();checks.append('Legacy industry')
    page.locator('[data-mode="dea"]').click();page.click('#loadExample');page.click('#run');page.wait_for_selector('#results',timeout=60000);checks.append('Legacy health DEA')
    page.click('#uTab');page.locator('#uInput details').evaluate('(e)=>e.open=true');page.locator('#uModel').fill('{invalid');page.click('#uRun');assert page.locator('#uStatus').get_attribute('class')=='status bad';checks.append('Invalid JSON rejected')
    assert not errors,errors
    browser.close()
(P/'results/browser_tests.json').write_text(json.dumps({'checks':checks,'page_errors':errors},indent=2))
print('\n'.join(checks))
