#!/usr/bin/env python3
"""Regenera el sitio a partir de las dos bases (ATP y WTA).

Uso:
  python src/construir_todo.py              reconstruye solo las páginas (rápido, con los modelos ya entrenados)
  python src/construir_todo.py --consultas  limpia las bases y regenera los datos de las 3 consultas (rápido)
  python src/construir_todo.py --entrenar   limpia las bases, reentrena los modelos de calculadora y predictor y reconstruye (varios minutos)
  python src/construir_todo.py --todo       todo lo anterior

Para actualizar con partidos nuevos: reemplaza los dos CSV de data/raw/ (mismas columnas) y corre --todo.
"""
import subprocess, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
args = set(sys.argv[1:])
if "--todo" in args:
    args |= {"--entrenar", "--consultas"}


def correr(script, *extra):
    print(f"\n>>> {script} {' '.join(extra)}")
    subprocess.run([sys.executable, str(SRC / script), *extra], check=True)


if args & {"--entrenar", "--consultas"}:
    correr("preparar_bases.py")
if "--entrenar" in args:
    correr("calculadora/limpiar_datos.py")
    for liga in ("atp", "wta"):
        correr("calculadora/entrenar_modelos.py", liga)
    for liga in ("atp", "wta"):
        correr("predictor/entrenar_modelo.py", liga)
if "--consultas" in args:
    correr("consultas/preparar_consulta_simple.py")
    for liga in ("atp", "wta"):
        correr("consultas/preparar_consulta_segmentos.py", liga)
correr("calculadora/construir_calculadora.py")
correr("predictor/construir_pagina.py")
print("\nListo. Abre index.html")
