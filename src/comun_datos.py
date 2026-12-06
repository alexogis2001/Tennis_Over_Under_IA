"""Acceso común a las bases limpias (ATP y WTA) para todos los scripts.

Las bases salen de src/preparar_bases.py y quedan en data/processed/<liga>_base.csv
con los nombres de columna originales de los CSV DATASET_APUESTAS_TENNIS_-_Data_<LIGA>.csv.
"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
LIGAS = ("atp", "wta")
RAW = {l: BASE / "data" / "raw" / f"DATASET_APUESTAS_TENNIS_-_Data_{l.upper()}.csv" for l in LIGAS}
BASE_CSV = {l: BASE / "data" / "processed" / f"{l}_base.csv" for l in LIGAS}

# nombre original -> nombre "clásico" que usan los scripts de modelos y consultas
RENOMBRAR = {"W_Rank": "WRank", "L_Rank": "LRank", "W_Pts": "WPts", "L_Pts": "LPts",
             "Odd_W": "B365W", "Odd_L": "B365L", "Best_Of": "Best of",
             "W_Sets": "Wsets", "L_Sets": "Lsets", "Total_Games_In_Sets": "TotalGames",
             "Total_Sets": "TotalSets",
             **{f"W{i}_Set": f"W{i}" for i in range(1, 6)}, **{f"L{i}_Set": f"L{i}" for i in range(1, 6)}}


def cargar_base(liga):
    """Base limpia de una liga con columnas 'clásicas' (WRank, B365W, Best of, W1..W5, TotalGames...)."""
    d = pd.read_csv(BASE_CSV[liga], low_memory=False).rename(columns=RENOMBRAR)
    for i in range(1, 6):                       # WTA no tiene sets 4 y 5
        for p in "WL":
            if f"{p}{i}" not in d:
                d[f"{p}{i}"] = float("nan")
    d["Liga"] = liga.upper()
    return d
