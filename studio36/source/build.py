from pathlib import Path
import json
P=Path(__file__).resolve().parents[1]; S=P/'source'
t=(S/'template.html').read_text().replace('MORE Studio Public 1.0','MORE Studio 2.5').replace('MORE<span> Studio</span> / Public 1.0','MORE<span> Studio</span> / Universal 2.5').replace('V16 · Hors ligne','2.5 · Hors ligne').replace('V16 foundations','2.5 foundations')
# Separate the existing workflows from the new generalized mode without changing their element IDs.
t=t.replace('<main>','<main><nav class="row" aria-label="Modes"><button class="primary" id="uTab" data-fr="MORE Universal 2.5" data-en="MORE Universal 2.5"></button><button id="lTab" data-fr="MORE : données, industrie, interventions" data-en="MORE: data, industry, interventions"></button></nav>'+ (S/'universal_panel.html').read_text()+'<div id="legacyApp" hidden>')
t=t.replace('</main>','</div></main>').replace('<script>/*ENGINE*/</script>','<script id="moreEngine">/*ENGINE*/</script>')
data='const HEALTH_CSV='+json.dumps((P/'examples/exemple_sante.csv').read_text(),ensure_ascii=False)+';const ENERGY_CSV='+json.dumps((P/'examples/exemple_energie.csv').read_text())+';const ENERGY_Q=80;const MORE25_EXAMPLES='+json.dumps({f.stem:json.loads(f.read_text()) for f in sorted((P/'examples').glob('*.json'))},ensure_ascii=False)+';'
t=t.replace('/*ENGINE*/',(S/'engine.js').read_text()+'\n'+(S/'research35.js').read_text()).replace('/*DATA*/',data).replace('/*UI*/',(S/'ui.js').read_text()+'\n'+(S/'universal_ui.js').read_text())
t=t.replace('MORE Studio 2.5','MORE Studio 3.0').replace(' / Universal 2.5',' / Advanced 3.0').replace('2.5 · Hors ligne','3.0 · Hors ligne')
t=t.replace('data-fr="MORE Universal 2.5" data-en="MORE Universal 2.5"','data-fr="Modèles LP/MILP et finis" data-en="LP/MILP and finite models"')
t=t.replace('<button class="primary" id="uTab"','<button id="aTab" data-fr="Modules avancés 3.0" data-en="Advanced modules 3.0"></button><button class="primary" id="uTab"')
t=t.replace('<section id="universalApp">',(S/'advanced_panel.html').read_text()+'<section id="universalApp">')
adv='const MORE30_EXAMPLES='+json.dumps({f.stem:json.loads(f.read_text()) for f in sorted((P/'advanced_examples').glob('*.json'))},ensure_ascii=False)+';'
t=t.replace('</body>', '<script>'+adv+'\n'+(S/'advanced_ui.js').read_text()+'</script></body>')
t=t.replace('<main>','<main><p style="padding:12px;border:1px solid #a5b7bf;border-radius:8px;background:#fff;color:#173b50">MORE Studio Desktop 3.6.0-rc1 — MORE Edition / Research preview. Engine 3.0 plus applied 3.1–3.5 modules; see integration scope. Synthetic examples; no general optimality or causal guarantee.</p>',1)
t=t.replace('</body>','<details style="padding:20px"><summary>Copyright and license / Licence</summary><pre style="white-space:pre-wrap">'+(P/'LICENSE-MIT.txt').read_text()+'</pre><p>MIT applies to original code only; see LICENSE_SCOPE.md.</p></details></body>')
t=t.replace('MORE Studio 3.0</title>', 'MORE Studio Desktop 3.6.0-rc1</title>').replace(' / Advanced 3.0',' / MORE Edition 3.6.0-rc1')
t=t.replace('<nav class="row" aria-label="Modes">','<nav class="row" aria-label="Modes"><button id="mrTab" data-fr="Recherche MORE 3.1–3.5" data-en="MORE research 3.1–3.5"></button>').replace('</nav>', '</nav>'+ (S/'research_panel.html').read_text(),1)
t=t.replace('</body>','<script>'+ (S/'research_ui.js').read_text()+'</script></body>')
(P/'web').mkdir(exist_ok=True)
(P/'web/MORE_Studio_3.0.html').write_text(t)
