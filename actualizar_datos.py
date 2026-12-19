#!/usr/bin/env python3
"""Actualiza el sitio de tenis después de reemplazar los CSV.

QUÉ HACE
  1. Revisa que los dos CSV de data/raw/ existan y tengan las columnas y fechas esperadas.
  2. Limpia las bases y las guarda en data/processed/ (atp_base.csv, wta_base.csv, ...).
  3. Regenera los datos de las páginas: consulta simple, segmentos ATP/WTA, calculadora y predictor.
  4. Reentrena los modelos del predictor y la calculadora (tarda varios minutos). Con --rapido se omite.
  5. Prepara los rankings (data/raw/rankings_atp_wta_singles.csv) para el botón «Consultar ranking» de la página
     «Partido»: repara puestos, limpia nombres y genera paginas/captura/rankings.js (segundos, siempre se hace).
  6. Muestra un resumen: cuántos partidos nuevos entraron y hasta qué fecha llega cada base.

CÓMO USARLO
  1. Reemplaza estos dos archivos (mismo nombre, misma carpeta):
       data/raw/DATASET_APUESTAS_TENNIS_-_Data_ATP.csv
       data/raw/DATASET_APUESTAS_TENNIS_-_Data_WTA.csv
     (python descargar_datos.py los baja de Google Sheets y además actualiza data/raw/rankings_atp_wta_singles.csv)
  2. Corre, desde la carpeta del proyecto:
       python actualizar_datos.py              -> TODO: limpia, reentrena modelos y reconstruye páginas (varios minutos)
       python actualizar_datos.py --rapido     -> solo limpia y actualiza las consultas (segundos); predictor y
                                                  calculadora NO ven los partidos nuevos
       python actualizar_datos.py --revisar    -> solo revisa los CSV, no cambia nada
  3. Abre index.html.

Requisitos: pip install -r requirements.txt
"""
import subprocess
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
SRC = BASE / "src"
LIGAS = ("atp", "wta")
RAW = {l: BASE / "data" / "raw" / f"DATASET_APUESTAS_TENNIS_-_Data_{l.upper()}.csv" for l in LIGAS}
PROC = {l: BASE / "data" / "processed" / f"{l}_base.csv" for l in LIGAS}

# Columnas que el proyecto necesita en los dos CSV (el resto puede variar)
OBLIGATORIAS = [
    "Tournament", "Date", "Surface", "Round", "Best_Of", "Winner", "Loser",
    "W_Rank", "L_Rank", "W_Pts", "L_Pts", "W1_Set", "L1_Set", "W2_Set", "L2_Set", "W3_Set", "L3_Set",
    "W_Sets", "L_Sets", "Comment", "Odd_W", "Odd_L", "Day", "Month", "Year",
    "Total_Games_In_Sets", "Total_Sets", "Score",
]
OBLIGATORIAS_ATP = ["W4_Set", "L4_Set", "W5_Set", "L5_Set"]


def fechas(d):
    return pd.to_datetime(dict(year=d["Year"], month=d["Month"], day=d["Day"]), errors="coerce")


def revisar():
    """Valida los CSV. Devuelve (ok, resumen_previo)."""
    ok = True
    print("== Revisión de los CSV ==")
    for l in LIGAS:
        ruta = RAW[l]
        if not ruta.exists():
            print(f"  [ERROR] {l.upper()}: no existe {ruta.relative_to(BASE)}")
            ok = False
            continue
        try:
            d = pd.read_csv(ruta, low_memory=False)
        except Exception as e:  # archivo dañado, codificación, etc.
            print(f"  [ERROR] {l.upper()}: no se pudo leer ({e})")
            ok = False
            continue
        falta = [c for c in OBLIGATORIAS + (OBLIGATORIAS_ATP if l == "atp" else []) if c not in d.columns]
        if falta:
            print(f"  [ERROR] {l.upper()}: faltan columnas: {', '.join(falta)}")
            ok = False
            continue
        f = fechas(d)
        malas = int(f.isna().sum())
        antes_2000 = int((f < "2000-01-01").sum())
        futuras = int((f > pd.Timestamp.today()).sum())
        validas = f[(f >= "2000-01-01") & (f <= pd.Timestamp.today())]
        print(f"  {l.upper()}: {len(d):,} filas | {validas.min():%d/%m/%Y} a {validas.max():%d/%m/%Y}")
        if malas:
            print(f"     aviso: {malas} filas con fecha inválida (se descartan)")
        if antes_2000:
            print(f"     aviso: {antes_2000} filas anteriores al 2000 (se descartan)")
        if futuras:
            print(f"     aviso: {futuras} filas con fecha futura (se descartan)")
        dup = int(d.duplicated(["Tournament", "Date", "Round", "Winner", "Loser", "Score"]).sum())
        if dup:
            print(f"     aviso: {dup} filas duplicadas (se descartan)")
    return ok


def estado_previo():
    """Filas y última fecha de las bases limpias actuales (antes de actualizar)."""
    out = {}
    for l in LIGAS:
        if PROC[l].exists():
            d = pd.read_csv(PROC[l], usecols=["Day", "Month", "Year"], low_memory=False)
            out[l] = (len(d), fechas(d).max())
    return out


def correr(script, *extra):
    print(f"\n>>> {script} {' '.join(extra)}")
    subprocess.run([sys.executable, str(SRC / script), *extra], check=True, cwd=BASE)


def correr_opcional(script, *extra):
    """Como correr(), pero si falla solo avisa: los rankings no deben frenar la actualización de los datos."""
    print(f"\n>>> {script} {' '.join(extra)}")
    r = subprocess.run([sys.executable, str(SRC / script), *extra], cwd=BASE)
    if r.returncode != 0:
        print("  [aviso] No se actualizaron los rankings; el botón «Consultar ranking» usa los de la última vez.")


def main():
    args = set(sys.argv[1:])
    if args - {"--revisar", "--rapido"}:
        print(__doc__)
        sys.exit(1)

    ok = revisar()
    if not ok:
        print("\nCorrige los errores de arriba y vuelve a correr. No se cambió nada.")
        sys.exit(1)
    if "--revisar" in args:
        print("\nTodo bien. (Modo --revisar: no se modificó nada.)")
        return

    previo = estado_previo()

    # 1) limpieza común -> data/processed/<liga>_base.csv
    correr("preparar_bases.py")

    # 2) modelos (se omiten con --rapido)
    if "--rapido" not in args:
        correr("calculadora/limpiar_datos.py")
        for l in LIGAS:
            correr("calculadora/entrenar_modelos.py", l)
        for l in LIGAS:
            correr("predictor/entrenar_modelo.py", l)

    # 3) rankings para la página «Partido» (rápido; no detiene la actualización si falta el CSV)
    correr_opcional("preparar_rankings.py")

    # 4) consultas y páginas
    correr("consultas/preparar_consulta_simple.py")
    for l in LIGAS:
        correr("consultas/preparar_consulta_segmentos.py", l)
    correr("calculadora/construir_calculadora.py")
    correr("predictor/construir_pagina.py")

    # 5) resumen
    print("\n==================== RESUMEN ====================")
    for l in LIGAS:
        d = pd.read_csv(PROC[l], usecols=["Day", "Month", "Year"], low_memory=False)
        hasta = fechas(d).max()
        linea = f"{l.upper()}: {len(d):,} partidos limpios, hasta {hasta:%d/%m/%Y}"
        if l in previo:
            n0, h0 = previo[l]
            linea += f"  (antes {n0:,} hasta {h0:%d/%m/%Y}; {len(d) - n0:+,} partidos)"
        print(linea)
    if "--rapido" in args:
        print("\nNota: modo --rapido. Las consultas (simple y segmentos) sí se actualizaron, pero el Predictor y la")
        print("Calculadora siguen con los datos de la última vez que reentrenaste. Corre sin --rapido para actualizarlos.")
    print("\nListo. Abre index.html")


if __name__ == "__main__":
    main()
