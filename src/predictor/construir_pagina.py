"""Paso 2: une plantillas/predictor.html + modelos/predictor/*.json y genera paginas/predictor/index.html (un solo archivo)."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
M = BASE / 'modelos' / 'predictor'
tpl = (BASE / 'plantillas' / 'predictor.html').read_text(encoding='utf-8')
leer = lambda n: (M / n).read_text(encoding='utf-8')
data = '{"ATP":%s,"WTA":%s}' % (leer('matches_atp.json'), leer('matches_wta.json'))
model = '{"ATP":%s,"WTA":%s}' % (leer('model_atp.json'), leer('model_wta.json'))
html = tpl.replace('__DATA_JSON__', data).replace('__MODEL_JSON__', model)
out = BASE / 'paginas' / 'predictor'
out.mkdir(parents=True, exist_ok=True)
(out / 'index.html').write_text(html, encoding='utf-8')
print('Listo: paginas/predictor/index.html (%.1f MB)' % (len(html.encode('utf-8')) / 1e6))
