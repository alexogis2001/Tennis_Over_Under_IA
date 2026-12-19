#!/usr/bin/env python3
"""Prepara los rankings ATP/WTA para la página «Partido» (botón «Consultar ranking»).

Entrada : data/raw/rankings_atp_wta_singles.csv   (columnas Circuito, Ranking, Jugador, Puntos)
Salida  : data/processed/rankings_limpio.csv  y  paginas/captura/rankings.js

Además repara errores conocidos del CSV:
  * WTA: el puesto venía pegado al movimiento de la flecha (44 con +1 salía 441, 65 con +10 salía 6510).
    Se recupera usando que la lista viene ordenada: el puesto es el prefijo del número que sea mayor o
    igual al puesto anterior y no pase de la posición de la fila (los empates hacen que el puesto sea menor).
  * ATP: el CSV trae, después del ranking, una segunda tabla de la página (puestos que reinician). Se corta
    donde el puesto baja por primera vez.
  * ATP (puestos bajos): nombres con el movimiento pegado ('Y. Zeng -.' -> 'Zeng Y.').
Uso: python src/preparar_rankings.py
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun_datos import BASE

RAW = BASE / "data" / "raw" / "rankings_atp_wta_singles.csv"
PROC = BASE / "data" / "processed" / "rankings_limpio.csv"
JS = BASE / "paginas" / "captura" / "rankings.js"
COLUMNAS = ["Circuito", "Ranking", "Jugador", "Puntos"]


def reparar_puestos(rank_crudo):
    """Devuelve los puestos corregidos (lista de int) a partir de los puestos tal como vienen en el CSV."""
    salida, previo = [], 1
    for pos, r in enumerate(rank_crudo, start=1):
        s = str(int(r))
        candidatos = [int(s[:k]) for k in range(1, len(s) + 1)]
        validos = [c for c in candidatos if previo <= c <= pos]
        if validos:
            puesto = max(validos)
        else:  # no encaja: el más cercano a la posición, sin pasar de ella
            puesto = min(candidatos, key=lambda c: abs(c - pos))
        salida.append(puesto)
        previo = puesto
    return salida


def limpiar_nombre(nombre):
    """'Zeng -.' mal formado -> 'Zeng Y.'; los nombres bien formados quedan igual."""
    n = re.sub(r"\s+", " ", str(nombre)).strip()
    m = re.fullmatch(r"(.+?) [\d+\-]+\.", n)          # termina en movimiento: '... -.' o '... 3.'
    if not m:
        return n
    nucleo = m.group(1).strip()
    m2 = re.fullmatch(r"([A-Za-z])\. (.+)", nucleo)   # 'Y. Zeng'
    if m2:
        return f"{m2.group(2).title()} {m2.group(1).upper()}."
    tokens = nucleo.split()
    if len(tokens) == 1:
        return tokens[0].title()
    return f"{' '.join(tokens[1:]).title()} {tokens[0][0].upper()}."


def main():
    if not RAW.exists():
        print(f"  [aviso] No existe {RAW.relative_to(BASE)}; la página no podrá consultar rankings.")
        return 1
    d = pd.read_csv(RAW, encoding="utf-8-sig")
    if not set(COLUMNAS) <= set(d.columns):
        print(f"  [ERROR] {RAW.name}: faltan columnas {sorted(set(COLUMNAS) - set(d.columns))}")
        return 1
    d = d[COLUMNAS].dropna()
    d["Circuito"] = d["Circuito"].astype(str).str.strip().str.upper()
    d = d[d["Circuito"].isin(["ATP", "WTA"])]
    partes, corregidos, descartadas = [], {}, {}
    for circ, g in d.groupby("Circuito", sort=False):
        g = g.reset_index(drop=True)
        puestos = reparar_puestos(g["Ranking"])
        corregidos[circ] = int((pd.Series(puestos) != g["Ranking"].astype(int)).sum())
        g["Ranking"] = puestos
        # La página de ATP trae una segunda tabla (puestos que reinician desde 29, 47, 54...): se descarta
        baja = g.index[g["Ranking"].diff() < 0]
        if len(baja):
            descartadas[circ] = len(g) - int(baja[0])
            g = g.iloc[: int(baja[0])]
        g["Jugador"] = g["Jugador"].map(limpiar_nombre)
        g["Puntos"] = g["Puntos"].astype(int)
        partes.append(g)
    limpio = pd.concat(partes, ignore_index=True)

    PROC.parent.mkdir(parents=True, exist_ok=True)
    limpio.to_csv(PROC, index=False, encoding="utf-8-sig")

    fecha = datetime.fromtimestamp(RAW.stat().st_mtime).strftime("%d/%m/%Y")
    datos = {c: g[["Jugador", "Ranking", "Puntos"]].values.tolist() for c, g in limpio.groupby("Circuito")}
    js = "window.RANKINGS=" + json.dumps({"fecha": fecha, **datos}, ensure_ascii=False, separators=(",", ":")) + ";"
    JS.write_text(js, encoding="utf-8")
    for c in ("ATP", "WTA"):
        extra = f", {descartadas[c]:,} filas de una segunda tabla descartadas" if c in descartadas else ""
        print(f"  {c}: {len(datos.get(c, [])):,} jugadores ({corregidos.get(c, 0):,} puestos corregidos{extra})")
    print(f"  Rankings del {fecha} -> {JS.relative_to(BASE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
