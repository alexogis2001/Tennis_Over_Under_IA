"""Genera paginas/consulta-simple/js/data.js (ATP + WTA) y data/processed/partidos_limpios.csv.

Entrada: data/processed/<liga>_base.csv (sale de src/preparar_bases.py)
Uso (desde la raíz del proyecto):  python src/consultas/preparar_consulta_simple.py
Requiere: pandas, numpy
"""
import json
import sys
import numpy as np
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun_datos import BASE, LIGAS, cargar_base

PAGINA = BASE / 'paginas' / 'consulta-simple'
SUPERFICIES = ['Hard', 'Clay', 'Grass', 'Carpet', 'Greenset']
ETIQ_SUP = ['Dura', 'Arcilla', 'Césped', 'Carpet', 'Greenset']
RONDAS = ['1st Round', '2nd Round', '3rd Round', '4th Round', 'Quarterfinals', 'Semifinals', 'The Final', 'Round Robin']
ETIQ_RONDA = ['1ª ronda', '2ª ronda', '3ª ronda', '4ª ronda', 'Cuartos', 'Semifinales', 'Final', 'Round robin']

filas, tablas = [], []
for li, liga in enumerate(LIGAS):
    d = cargar_base(liga)
    for col in ['WRank', 'LRank', 'Wsets', 'Lsets', 'B365W', 'B365L']:
        d[col] = pd.to_numeric(d[col], errors='coerce')
    d = d[d.Surface.isin(SUPERFICIES) & d.Round.isin(RONDAS)].copy()
    # Sets coherentes con el formato (3 sets: gana 2; 5 sets: gana 3)
    need = np.where(d['Best of'] == 3, 2, 3)
    d = d[(d.Wsets == need) & (d.Lsets <= need - 1)]
    # Cuotas y rankings válidos
    d = d.dropna(subset=['B365W', 'B365L', 'WRank', 'LRank'])
    d = d[(d.B365W > 1) & (d.B365L > 1) & (d.B365W != d.B365L) & (d.WRank > 0) & (d.LRank > 0)]
    # El marcador debe tener tantos sets como Wsets+Lsets
    d = d[d.Score.astype(str).str.count('-') == (d.Wsets + d.Lsets)]
    # Total de juegos recalculado desde los sets
    d['TotalJuegos'] = d[['W1', 'L1', 'W2', 'L2', 'W3', 'L3', 'W4', 'L4', 'W5', 'L5']].fillna(0).sum(axis=1)

    fw = d.B365W < d.B365L                      # favorito = menor cuota
    d['CuotaFav'] = np.where(fw, d.B365W, d.B365L).round(2)
    d['CuotaRival'] = np.where(fw, d.B365L, d.B365W).round(2)
    d['RankFav'] = np.where(fw, d.WRank, d.LRank).astype(int)
    d['RankRival'] = np.where(fw, d.LRank, d.WRank).astype(int)
    d['Year'] = pd.to_numeric(d.Year)
    filas += [[float(a), float(b), int(x), int(y), RONDAS.index(r), int(t), int(yr), SUPERFICIES.index(s), int(bo), li]
              for a, b, x, y, r, t, yr, s, bo in zip(d.CuotaFav, d.CuotaRival, d.RankFav, d.RankRival,
                                                      d.Round, d.TotalJuegos, d.Year, d.Surface, d['Best of'])]
    tablas.append(d)
    print(f'{liga.upper()}: {len(d):,} partidos')

cabecera = ('// Datos generados por src/consultas/preparar_consulta_simple.py\n'
            '// Fila: [cuotaFav, cuotaRival, rankFav, rankRival, ronda, juegos, año, superficie, mejorDe, liga(0=ATP,1=WTA)]\n')
js = (cabecera + 'const D=' + json.dumps(filas, separators=(',', ':')) +
      ', R=' + json.dumps([{'t': t} for t in ETIQ_RONDA], ensure_ascii=False) +
      ', S=' + json.dumps(ETIQ_SUP, ensure_ascii=False) +
      ', L=' + json.dumps(['ATP', 'WTA']) + ';\n')
(PAGINA / 'js' / 'data.js').write_text(js, encoding='utf-8')

cols = ['Liga', 'Date', 'Year', 'Tournament', 'Surface', 'Round', 'Best of', 'Winner', 'Loser', 'Score',
        'CuotaFav', 'CuotaRival', 'RankFav', 'RankRival', 'TotalJuegos']
pd.concat(tablas)[cols].to_csv(BASE / 'data' / 'processed' / 'partidos_limpios.csv', index=False)
print(f'{len(filas):,} partidos -> paginas/consulta-simple/js/data.js y data/processed/partidos_limpios.csv')
