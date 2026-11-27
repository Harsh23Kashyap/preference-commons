"""Package aggregate-only saved results; no user text or private row records enter the site."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
site=ROOT/'website'
summary=json.loads((ROOT/'results/summary.json').read_text())
counts=json.loads((ROOT/'derived/aggregate-counts.json').read_text())
selection=json.loads((ROOT/'results/development-selection.json').read_text())
data={'summary':summary,'counts':counts,'selection':{'training_group_weights':selection['training_group_weights']},'schema_version':1}
(site/'data.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n')
css=(site/'styles.css').read_text()
editor=(ROOT/'../flavio-calmon/website/editor.html').read_text().replace('Libre Franklin','Public Sans')
(site/'editor.html').write_text(editor)
html=(site/'template.html').read_text().replace('<!--PAGE_STYLES-->',css).replace('<!--EDITOR-->',editor)
(site/'index.html').write_text(html)
print(f'Built aggregate site data: {(site/"data.json").stat().st_size:,} bytes')
