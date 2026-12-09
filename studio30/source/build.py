from pathlib import Path
import json
P=Path(__file__).resolve().parents[1]; S=P/'source'
t=(S/'template.html').read_text().replace('MORE Studio Public 1.0','MORE Studio 2.5').replace('MORE<span> Studio</span> / Public 1.0','MORE<span> Studio</span> / Universal 2.5').replace('V16 · Hors ligne','2.5 · Hors ligne').replace('V16 foundations','2.5 foundations')
# Separate the existing workflows from the new generalized mode without changing their element IDs.
t=t.replace('<main>','<main><nav class="row" aria-label="Modes"><button class="primary" id="uTab" data-fr="MORE Universal 2.5" data-en="MORE Universal 2.5"></button><button id="lTab" data-fr="DEA, industrie et catalogues" data-en="DEA, industry and catalogues"></button></nav>'+ (S/'universal_panel.html').read_text()+'<div id="legacyApp" hidden>')
t=t.replace('</main>','</div></main>').replace('<script>/*ENGINE*/</script>','<script id="moreEngine">/*ENGINE*/</script>')
data='const HEALTH_CSV='+json.dumps((P/'examples/exemple_sante.csv').read_text(),ensure_ascii=False)+';const ENERGY_CSV='+json.dumps((P/'examples/exemple_energie.csv').read_text())+';const ENERGY_Q=0.4957968650735023;const MORE25_EXAMPLES='+json.dumps({f.stem:json.loads(f.read_text()) for f in sorted((P/'examples').glob('*.json'))},ensure_ascii=False)+';'
t=t.replace('/*ENGINE*/',(S/'engine.js').read_text()).replace('/*DATA*/',data).replace('/*UI*/',(S/'ui.js').read_text()+'\n'+(S/'universal_ui.js').read_text())
t=t.replace('MORE Studio 2.5','MORE Studio 3.0').replace(' / Universal 2.5',' / Advanced 3.0').replace('2.5 · Hors ligne','3.0 · Hors ligne')
t=t.replace('data-fr="MORE Universal 2.5" data-en="MORE Universal 2.5"','data-fr="Modèles LP/MILP et finis" data-en="LP/MILP and finite models"')
t=t.replace('<button class="primary" id="uTab"','<button id="aTab" data-fr="Modules avancés 3.0" data-en="Advanced modules 3.0"></button><button class="primary" id="uTab"')
t=t.replace('<section id="universalApp">',(S/'advanced_panel.html').read_text()+'<section id="universalApp">')
adv='const MORE30_EXAMPLES='+json.dumps({f.stem:json.loads(f.read_text()) for f in sorted((P/'advanced_examples').glob('*.json'))},ensure_ascii=False)+';'
t=t.replace('</body>', '<script>'+adv+'\n'+(S/'advanced_ui.js').read_text()+'</script></body>')
(P/'web/MORE_Studio_3.0.html').write_text(t)
