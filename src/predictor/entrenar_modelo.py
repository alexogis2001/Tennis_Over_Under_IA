"""Paso 1: entrena el modelo del predictor y exporta, por liga, modelos/predictor/model_<liga>.json y matches_<liga>.json.

Uso:   python src/predictor/entrenar_modelo.py [atp|wta]     (sin argumento = las dos)
Entrada: data/processed/<liga>_base.csv (sale de src/preparar_bases.py)
"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun_datos import BASE, LIGAS, cargar_base

OUT = BASE / 'modelos' / 'predictor'
OUT.mkdir(parents=True, exist_ok=True)


def entrenar(liga):
    # ---------- 1. Datos (base común ya limpia) ----------
    df = cargar_base(liga)
    for c in ['WRank', 'LRank', 'WPts', 'LPts', 'B365W', 'B365L']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df['Best of'] = df['Best of'].astype(int)
    df['TotalGames'] = df['TotalGames'].astype(int)
    df['Dt'] = pd.to_datetime(df['Date'], format='%d/%m/%Y').dt.strftime('%Y-%m-%d')
    df['Sf'] = df['Surface'].map({'Hard': 'H', 'Clay': 'C', 'Grass': 'G', 'Carpet': 'K'})
    df = df.dropna(subset=['Sf']).copy()
    BOS = [int(b) for b in sorted(df['Best of'].unique())]
    print(f'{liga.upper()} - partidos completos:', len(df), '|', df.Dt.min(), 'a', df.Dt.max())

    # ---------- 2. Datos compactos para la pagina (historial, H2H, similares) ----------
    d2 = df.copy()
    for c in ['WRank', 'LRank', 'WPts', 'LPts', 'B365W', 'B365L']:
        d2[c] = d2[c].fillna(-1)
        d2.loc[d2[c] <= 0, c] = -1
    cols = ['Dt', 'Sf', 'Best of', 'Winner', 'Loser', 'WRank', 'LRank', 'WPts', 'LPts', 'B365W', 'B365L', 'Score', 'TotalGames']
    compact = d2[cols].values.tolist()
    for r in compact:
        for i in (5, 6, 7, 8):
            r[i] = int(r[i])
        for i in (9, 10):
            r[i] = round(float(r[i]), 2) if r[i] != -1 else -1
    (OUT / f'matches_{liga}.json').write_text(json.dumps(compact, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')

    # ---------- 3. Modelo ----------
    m = df[(df.WRank > 0) & (df.LRank > 0) & (df.WPts > 0) & (df.LPts > 0) & (df.B365W > 0) & (df.B365L > 0)]
    m = m.sort_values('Dt').reset_index(drop=True)

    def feats(d):
        # favorito = menor cuota (no el ganador): asi no hay fuga de informacion del resultado
        p1 = 1 / d.B365W; p2 = 1 / d.B365L; pn1 = p1 / (p1 + p2); fav = pn1 >= 0.5
        X = pd.DataFrame({'bo': d['Best of'], 'favp': np.maximum(pn1, 1 - pn1),
            'rk_fav': np.where(fav, d.WRank, d.LRank), 'rk_dog': np.where(fav, d.LRank, d.WRank),
            'pt_fav': np.where(fav, d.WPts, d.LPts), 'pt_dog': np.where(fav, d.LPts, d.WPts),
            'o_fav': np.where(fav, d.B365W, d.B365L), 'o_dog': np.where(fav, d.B365L, d.B365W), 'over': p1 + p2})
        X['lrk_gap'] = np.abs(np.log(d.WRank) - np.log(d.LRank))
        X['lrk_min'] = np.log(np.minimum(d.WRank, d.LRank))
        X['lpt_gap'] = np.abs(np.log(d.WPts) - np.log(d.LPts))
        for s in 'HCGK':
            X['s_' + s] = (d.Sf == s).astype(int)
        return X

    X = feats(m); y = m.TotalGames.values; mcols = list(X.columns)
    tr = (m.Dt < '2023-01-01').values; te = ~tr
    P = dict(n_estimators=250, max_depth=3, learning_rate=0.05, subsample=0.8, min_samples_leaf=30, random_state=1)

    # validacion cronologica: entrena hasta 2022, prueba 2023+
    g0 = GradientBoostingRegressor(**P).fit(X[tr], y[tr])
    pr = g0.predict(X[te]); resid = y[te] - pr
    grupo = (m.Sf + m['Best of'].astype(str))
    base = pd.Series(y[tr]).groupby(grupo[tr].values).mean()
    print('Error medio (juegos) | promedio por grupo: %.3f | modelo: %.3f' % (
        mean_absolute_error(y[te], grupo[te].map(base).values), mean_absolute_error(y[te], pr)))

    # errores reales del modelo por Superficie + Best of (para rango y probabilidad over/under)
    sf_te = m.Sf[te].values; bo_te = m['Best of'][te].values; res = {}
    for sf in 'HCGK':
        for bo in BOS:
            k = (sf_te == sf) & (bo_te == bo)
            sel = k if k.sum() >= 120 else (bo_te == bo)   # pocos datos (ej. Carpet): usa todo ese Best of
            res[sf + str(bo)] = np.round(np.sort(resid[sel]), 2).tolist()

    # modelo final con todos los datos
    g = GradientBoostingRegressor(**P).fit(X, y)
    trees = [{'f': e.tree_.feature.tolist(), 't': [round(float(v), 6) for v in e.tree_.threshold],
              'l': e.tree_.children_left.tolist(), 'r': e.tree_.children_right.tolist(),
              'v': [round(float(v), 5) for v in e.tree_.value[:, 0, 0]]} for e in g.estimators_[:, 0]]
    model = {'cols': mcols, 'init': float(g.init_.constant_.ravel()[0]), 'lr': P['learning_rate'], 'trees': trees, 'res': res}
    (OUT / f'model_{liga}.json').write_text(json.dumps(model, separators=(',', ':')), encoding='utf-8')
    print(f'Listo {liga.upper()}: modelos/predictor/model_{liga}.json y matches_{liga}.json')


if __name__ == '__main__':
    for l in [a.lower() for a in sys.argv[1:]] or list(LIGAS):
        entrenar(l)
