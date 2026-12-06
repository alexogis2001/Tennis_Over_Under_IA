"""Funciones compartidas: carga de datos limpios, modelo y exportación a JSON."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import KFold

BASE = Path(__file__).resolve().parents[2]


def limpio(liga):
    return BASE / "data" / "processed" / f"{liga}_limpio.csv"


def modelo(liga):
    return BASE / "modelos" / "calculadora" / f"modelo_{liga}.json"


# Variables del modelo. Fav/Dog = jugador con la cuota más baja / más alta (NO ganador/perdedor).
FEATS = ["pFav", "OddFav", "OddDog", "RankFav", "RankDog", "RankDiff",
         "PtsFav", "PtsDog", "PtsRatio"]
SUPERFICIES = ["Hard", "Clay", "Grass", "Carpet"]


def cargar(liga="atp"):
    d = pd.read_csv(limpio(liga), low_memory=False)
    d["RankFav"] = d["RankFav"].clip(upper=500)
    d["RankDog"] = d["RankDog"].clip(upper=500)
    d["RankDiff"] = d["RankDog"] - d["RankFav"]
    d["PtsRatio"] = (d["PtsFav"] / d["PtsDog"]).clip(upper=50)
    d["pFav"] = (1 / d["OddFav"]) / ((1 / d["OddFav"]) + (1 / d["OddDog"]))
    for s in SUPERFICIES:
        d[s] = (d["Surface"] == s).astype(int)
    d["Date"] = pd.to_datetime(d["Date"], format="%d/%m/%Y", errors="coerce")
    return d.dropna(subset=["Date"]).sort_values("Date", kind="stable").reset_index(drop=True)


def gbm():
    return GradientBoostingRegressor(n_estimators=250, max_depth=3, learning_rate=0.03,
                                     subsample=0.8, min_samples_leaf=60, random_state=0)


def oof_mu(X, y, k=5):
    """Predicciones 'out-of-fold': cada partido se predice con un modelo que no lo vio."""
    o = np.zeros(len(y))
    for tr, te in KFold(k, shuffle=True, random_state=1).split(X):
        m = gbm().fit(X.iloc[tr], y.iloc[tr])
        o[te] = m.predict(X.iloc[te])
    return o


def make_hists(mu, tg, nb):
    """Agrupa partidos por juegos esperados (cuantiles) y guarda la distribución real de juegos."""
    qs = np.quantile(mu, np.linspace(0, 1, nb + 1))
    qs[0] -= 1e-9
    qs[-1] += 1e-9
    idx = np.digitize(mu, qs[1:-1])
    return [(mu[idx == b].mean(), tg[idx == b]) for b in range(nb)]


def arboles_a_json(m):
    return [{"f": e.tree_.feature.tolist(),
             "t": [round(float(v), 5) for v in e.tree_.threshold],
             "l": e.tree_.children_left.tolist(),
             "r": e.tree_.children_right.tolist(),
             "v": [round(float(v), 5) for v in e.tree_.value[:, 0, 0]]}
            for e in m.estimators_[:, 0]]


def predecir_json(modelo, x):
    """Mismo recorrido de árboles que hace la página web (JavaScript)."""
    s = modelo["init"]
    for t in modelo["trees"]:
        n = 0
        while t["l"][n] != -1:
            n = t["l"][n] if x[t["f"][n]] <= t["t"][n] else t["r"][n]
        s += modelo["lr"] * t["v"][n]
    return s
