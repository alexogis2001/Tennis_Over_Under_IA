#!/usr/bin/env python3
"""Paso 1 - Depuración para el modelo de la calculadora (ATP y WTA).

Uso:  python src/calculadora/limpiar_datos.py [atp|wta]     (sin argumento = las dos)
Entrada : data/processed/<liga>_base.csv   (sale de src/preparar_bases.py)
Salida  : data/processed/<liga>_limpio.csv  y  reports/limpieza_calculadora_log.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun_datos import BASE, LIGAS, cargar_base

LOG = BASE / "reports" / "limpieza_calculadora_log.csv"


def limpiar(liga):
    d = cargar_base(liga)
    log = [("Partidos de la base común", len(d))]

    def paso(nombre, df):
        log.append((nombre, len(df)))
        print(f"{len(df):>7}  {nombre}")
        return df

    print(f"\n== {liga.upper()} ==\n{len(d):>7}  Partidos de la base común")
    d = paso("Superficie conocida (Hard, Clay, Grass, Carpet)", d[d["Surface"].isin(["Hard", "Clay", "Grass", "Carpet"])])

    # Sets ganados por cada jugador, para comprobar que el partido terminó y el Best of es coherente
    wk = sum((d[f"W{i}"] > d[f"L{i}"]).astype(int) for i in range(1, 6))
    lk = sum((d[f"L{i}"] > d[f"W{i}"]).astype(int) for i in range(1, 6))
    d = d.assign(wk=wk, lk=lk)
    d = paso("Partido terminado (ganador con 2 sets en BO3 o 3 en BO5)",
             d[((d["wk"] == 2) & (d["lk"] <= 1)) | ((d["wk"] == 3) & (d["lk"] <= 2))])

    fix = (d["Best of"] == 3) & (d["wk"] == 3)           # ganó 3 sets => era Best of 5
    if liga == "atp":
        print(f"        Best of=3 pero el ganador ganó 3 sets (corregido a 5): {int(fix.sum())}")
        d.loc[fix, "Best of"] = 5
    else:                                                 # WTA solo juega a 3 sets: ese marcador es un error
        print(f"        WTA con 3 sets ganados (eliminados): {int(fix.sum())}")
        d = d[~fix]
    malo = (d["Best of"] == 5) & (d["wk"] == 2)
    print(f"        BO5 con 2 sets ganados (eliminados): {int(malo.sum())}")
    d = paso("Best of coherente con el score", d[~malo])
    d["Best of"] = d["Best of"].astype(int)

    minimo = np.where(d["Best of"] == 3, 12, 18)
    d = paso("TotalGames plausible (>=12 BO3, >=18 BO5, <=100)", d[(d["TotalGames"] >= minimo) & (d["TotalGames"] <= 100)])

    margen = 1 / d["B365W"] + 1 / d["B365L"]
    d = paso("Cuotas válidas (>1.00 y margen 1.00-1.25)", d[(d["B365W"] > 1) & (d["B365L"] > 1) & margen.between(1.0, 1.25)])
    d = paso("Ranking 1-3000 y puntos > 0",
             d[d["WRank"].between(1, 3000) & d["LRank"].between(1, 3000) & (d["WPts"] > 0) & (d["LPts"] > 0)])

    # Favorito = cuota más baja (no el ganador). Se reordena todo a Favorito / No favorito.
    fw = d["B365W"] <= d["B365L"]
    for nombre, w, l in [("Odd", "B365W", "B365L"), ("Rank", "WRank", "LRank"), ("Pts", "WPts", "LPts")]:
        d[nombre + "Fav"] = np.where(fw, d[w], d[l])
        d[nombre + "Dog"] = np.where(fw, d[l], d[w])
    d["FavWon"] = fw.astype(int)
    print(f"El favorito (cuota más baja) ganó el {d['FavWon'].mean():.1%} de los partidos.")

    salida = BASE / "data" / "processed" / f"{liga}_limpio.csv"
    d.drop(columns=["wk", "lk"]).to_csv(salida, index=False)
    print(f"Guardado: {salida.relative_to(BASE)}")
    return [(liga.upper(), a, b) for a, b in log]


if __name__ == "__main__":
    ligas = [a.lower() for a in sys.argv[1:]] or list(LIGAS)
    todo = []
    for l in ligas:
        todo += limpiar(l)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    nuevo = pd.DataFrame(todo, columns=["liga", "paso", "filas"])
    if LOG.exists():
        nuevo = pd.concat([pd.read_csv(LOG)[lambda x: ~x.liga.isin([l.upper() for l in ligas])], nuevo])
    nuevo.to_csv(LOG, index=False)
