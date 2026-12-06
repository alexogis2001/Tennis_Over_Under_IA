#!/usr/bin/env python3
"""Paso 0 - Limpieza común de las dos bases (ATP y WTA). Todas las páginas parten de aquí.

Entrada : data/raw/DATASET_APUESTAS_TENNIS_-_Data_ATP.csv y ..._Data_WTA.csv
Salida  : data/processed/atp_base.csv, wta_base.csv  y  reports/bases_log.csv

Reglas comunes (cada herramienta aplica después sus filtros propios, p. ej. exigir cuotas o puntos):
  1. Sin duplicados exactos (la temporada 2022 de ATP viene repetida).
  2. Solo Comment = Completed (sin retiros, walkovers ni descalificaciones).
  3. Fecha válida (Day/Month/Year) entre 2000 y hoy.
  4. Best of coherente: ATP 3 o 5; WTA solo 3.
  5. Total de juegos = suma de los sets del marcador, y mayor que 0.
Uso: python src/preparar_bases.py
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun_datos import BASE, LIGAS, RAW, BASE_CSV

NUM = ["Day", "Month", "Year", "Best_Of", "W_Rank", "L_Rank", "W_Pts", "L_Pts", "W_Sets", "L_Sets",
       "Odd_W", "Odd_L", "Total_Games_In_Sets", "Total_Sets"] + \
      [f"{p}{i}_Set" for i in range(1, 6) for p in "WL"]
BEST_OF = {"atp": (3, 5), "wta": (3,)}


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", ".").str.strip(), errors="coerce")


def preparar(liga):
    d = pd.read_csv(RAW[liga], low_memory=False)
    log = [("Filas en el archivo", len(d))]

    def paso(nombre, df):
        log.append((nombre, len(df)))
        print(f"  {len(df):>7}  {nombre}")
        return df

    print(f"== {liga.upper()} ==\n  {len(d):>7}  Filas en el archivo")
    for c in NUM:
        if c in d:
            d[c] = num(d[c])
    clave = ["Tournament", "Date", "Round", "Winner", "Loser", "Score", "W_Rank", "L_Rank", "Odd_W", "Odd_L"]
    n = int(d.duplicated(clave).sum())
    d = paso(f"Sin duplicados exactos (-{n})", d[~d.duplicated(clave)])
    d = paso("Solo Comment = Completed", d[d["Comment"].astype(str).str.strip() == "Completed"])
    f = pd.to_datetime(dict(year=d.Year, month=d.Month, day=d.Day), errors="coerce")
    d = d.assign(Date=f.dt.strftime("%d/%m/%Y"))
    d = paso("Fecha válida (2000 en adelante)", d[f.notna() & (f.dt.year >= 2000) & (f <= pd.Timestamp.today())])
    d = paso(f"Best of válido {BEST_OF[liga]}", d[d["Best_Of"].isin(BEST_OF[liga])])
    sets = 5 if liga == "atp" else 3
    suma = sum(d[f"{p}{i}_Set"].fillna(0) for i in range(1, sets + 1) for p in "WL")
    d = paso("Total de juegos = suma de sets (y > 0)", d[(suma == d["Total_Games_In_Sets"]) & (suma > 0)])
    d["Best_Of"] = d["Best_Of"].astype(int)
    d = d.sort_values(["Year", "Month", "Day"], kind="stable")
    BASE_CSV[liga].parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(BASE_CSV[liga], index=False)
    print(f"  -> {BASE_CSV[liga].relative_to(BASE)}  ({d.Date.iloc[0]} a {d.Date.iloc[-1]})")
    return [(liga.upper(), a, b) for a, b in log]


if __name__ == "__main__":
    todo = []
    for liga in LIGAS:
        todo += preparar(liga)
    (BASE / "reports").mkdir(exist_ok=True)
    pd.DataFrame(todo, columns=["liga", "paso", "filas"]).to_csv(BASE / "reports" / "bases_log.csv", index=False)
