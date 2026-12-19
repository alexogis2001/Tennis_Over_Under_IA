#!/usr/bin/env python3
"""Paso 3 - Validación (opcional pero recomendada).

Uso: python src/calculadora/validar_modelos.py [atp|wta] [mae] [paridad] [ronda]   (sin argumentos = ambas ligas y las tres pruebas)
  mae      Error fuera de muestra (último 20% por fecha) y calibración por cuartiles.
  paridad  Comprueba que los árboles exportados a JSON predicen igual que scikit-learn.
  ronda    Prueba si agregar la variable Round mejora la predicción (resultado: no mejora).
Resultados -> reports/validacion_atp.txt y reports/validacion_wta.txt
"""
import json
import sys
import subprocess
import numpy as np
import pandas as pd
from comun import cargar, gbm, predecir_json, FEATS, modelo, BASE

args = [a.lower() for a in sys.argv[1:]]
ligas = [a for a in args if a in ("atp", "wta")] or ["atp", "wta"]
modo = set(a for a in args if a not in ("atp", "wta")) or {"mae", "paridad", "ronda"}
if len(ligas) > 1:                       # una corrida por liga
    for l in ligas:
        subprocess.run([sys.executable, __file__, l, *sorted(modo)], check=True)
    sys.exit()
liga = ligas[0]
MODELO = modelo(liga)
df = cargar(liga)
BOS = [int(b) for b in sorted(df["Best of"].unique())]
GRUPOS = [(bo, s) for bo in BOS for s in ("Hard", "Clay", "Grass")]
lineas = [f"######## {liga.upper()} ({len(df):,} partidos) ########"]


def p(txt=""):
    print(txt)
    lineas.append(txt)


if "mae" in modo:
    p("== Error fuera de muestra: entrena con el 80% más antiguo, prueba con el 20% más reciente ==")
    for bo, s in GRUPOS:
        d = df[(df["Best of"] == bo) & (df["Surface"] == s)].reset_index(drop=True)
        cut = int(len(d) * 0.8)
        tr, te = d.iloc[:cut], d.iloc[cut:]
        m = gbm().fit(tr[FEATS], tr["TotalGames"])
        pred = m.predict(te[FEATS])
        mae = np.abs(pred - te["TotalGames"]).mean()
        base = np.abs(tr["TotalGames"].mean() - te["TotalGames"]).mean()
        linea = tr["TotalGames"].median()
        q = pd.qcut(pred, 4, labels=False, duplicates="drop")
        over = (te["TotalGames"] > linea).groupby(q).mean().round(3).tolist()
        p(f"BO{bo} {s:5s} n_test={len(te):5d}  MAE modelo={mae:.3f}  MAE solo-promedio={base:.3f}  "
          f"| % Over real por cuartil de juegos esperados (línea {linea}): {over}")
    p()

if "paridad" in modo:
    p("== Paridad JSON (lo que usa la web) vs scikit-learn ==")
    M = json.load(open(MODELO))
    rng = np.random.RandomState(0)
    peor = 0.0
    for bo, s in GRUPOS:
        d = df[(df["Best of"] == bo) & (df["Surface"] == s)].reset_index(drop=True)
        m = gbm().fit(d[FEATS], d["TotalGames"])
        for i in rng.choice(len(d), 5, replace=False):
            x = d[FEATS].iloc[i].tolist()
            peor = max(peor, abs(predecir_json(M["groups"][f"{bo}_{s}"], x) - float(m.predict(d[FEATS].iloc[[i]])[0])))
    p(f"Diferencia máxima en 30 partidos de prueba: {peor:.5f} juegos")
    p()

if "ronda" in modo:
    p("== ¿Agregar la ronda (Round) mejora la predicción? Ventanas temporales, 6 grupos ==")
    rondas = ["1st Round", "2nd Round", "3rd Round", "4th Round", "Quarterfinals", "Semifinals", "The Final", "Round Robin"]
    for r in rondas:
        df["R_" + r] = (df["Round"] == r).astype(int)
    RF = ["R_" + r for r in rondas]
    conjuntos = {"base": FEATS, "+Round (una columna por ronda)": FEATS + RF}
    err = {k: [] for k in conjuntos}
    for bo, s in GRUPOS:
        d = df[(df["Best of"] == bo) & (df["Surface"] == s)].reset_index(drop=True)
        n = len(d)
        for a, b in [(.6, .7), (.7, .8), (.8, .9), (.9, 1.0)]:
            tr, te = d.iloc[:int(n * a)], d.iloc[int(n * a):int(n * b)]
            for k, f in conjuntos.items():
                m = gbm().fit(tr[f], tr["TotalGames"])
                err[k] += list(np.abs(m.predict(te[f]) - te["TotalGames"].values))
    base = np.array(err["base"])
    for k in conjuntos:
        e = np.array(err[k])
        dif = e - base
        extra = "" if k == "base" else f"  diferencia={dif.mean():+.4f} (±{1.96 * dif.std() / np.sqrt(len(dif)):.4f})"
        p(f"{k:34s} MAE={e.mean():.4f}{extra}")
    p("Conclusión: la diferencia es ~0 -> la ronda no aporta; no se incluye en el modelo.")

(BASE / "reports").mkdir(exist_ok=True)
with open(BASE / "reports" / f"validacion_{liga}.txt", "w") as f:
    f.write("\n".join(lineas) + "\n")
