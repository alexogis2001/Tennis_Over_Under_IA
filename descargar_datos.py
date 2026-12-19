#!/usr/bin/env python3
"""Descarga los CSV de ATP y WTA desde Google Sheets y los guarda en data/raw/,
y después actualiza los rankings ATP/WTA (data/raw/rankings_atp_wta_singles.csv).

USO (desde la carpeta del proyecto, antes de actualizar):
  python descargar_datos.py                  -> datasets + rankings
  python descargar_datos.py --sin-rankings   -> solo los datasets
  python actualizar_datos.py

Los rankings se descargan con Playwright (pip install playwright y playwright install chromium, una sola vez).
Si esa parte falla, solo se avisa: se conserva el CSV de rankings anterior y los datasets se actualizan igual.

La hoja debe estar compartida como «Cualquier persona con el enlace: Lector».
Solo se reemplazan los CSV si las DOS descargas salen bien; si algo falla, no se cambia nada.
"""
import io
import subprocess
import sys
import time
import urllib.request

sys.dont_write_bytecode = True  # para no dejar __pycache__ en el repositorio

import pandas as pd

from actualizar_datos import BASE, RAW, OBLIGATORIAS, OBLIGATORIAS_ATP

HOJA_ID = "1hUftxJw-LjE-1Iyuy_bT5HNoLFD-cUR9VAG6gFn4tVI"
# gid = número de la pestaña (aparece al final del enlace de la hoja)
PESTANAS = {"atp": "1050850631", "wta": "2034800914"}
# Si la descarga trae menos de este porcentaje de las filas actuales, se considera incompleta
MINIMO_FILAS = 0.90


def descargar(gid, intentos=3):
    url = f"https://docs.google.com/spreadsheets/d/{HOJA_ID}/export?format=csv&gid={gid}"
    for i in range(1, intentos + 1):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                tipo = r.headers.get("Content-Type", "")
                datos = r.read()
            if "text/csv" not in tipo:
                raise RuntimeError("Google no devolvió un CSV; revisa que la hoja se pueda ver con el enlace")
            return datos
        except Exception as e:
            if i == intentos:
                raise
            print(f"     intento {i} falló ({e}); reintentando...")
            time.sleep(5 * i)


def validar(liga, datos):
    """Revisa columnas y cantidad de filas. Devuelve el número de filas."""
    d = pd.read_csv(io.BytesIO(datos), low_memory=False)
    necesarias = OBLIGATORIAS + (OBLIGATORIAS_ATP if liga == "atp" else [])
    falta = [c for c in necesarias if c not in d.columns]
    if falta:
        raise RuntimeError(f"faltan columnas: {', '.join(falta)}")
    if d.empty:
        raise RuntimeError("el archivo viene vacío")
    if RAW[liga].exists():
        actuales = len(pd.read_csv(RAW[liga], usecols=["Year"], low_memory=False))
        if len(d) < actuales * MINIMO_FILAS:
            raise RuntimeError(f"trae {len(d):,} filas y el archivo actual tiene {actuales:,}")
    return len(d)


def main():
    print("== Descarga desde Google Sheets ==")
    nuevos = {}
    for liga, gid in PESTANAS.items():
        try:
            datos = descargar(gid)
            filas = validar(liga, datos)
        except Exception as e:
            print(f"  [ERROR] {liga.upper()}: {e}")
            print("No se cambió ningún archivo.")
            sys.exit(1)
        nuevos[liga] = datos
        print(f"  {liga.upper()}: {filas:,} filas descargadas")

    for liga, datos in nuevos.items():
        RAW[liga].parent.mkdir(parents=True, exist_ok=True)
        temporal = RAW[liga].with_suffix(".tmp")
        temporal.write_bytes(datos)
        temporal.replace(RAW[liga])
        print(f"  -> {RAW[liga].relative_to(BASE)}")


def actualizar_rankings():
    """Corre rankings_atp_wta_singles.py. Si falla, no detiene nada: se queda el CSV anterior."""
    print("\n== Rankings ATP y WTA ==")
    try:
        r = subprocess.run([sys.executable, str(BASE / "rankings_atp_wta_singles.py")], cwd=BASE)
        if r.returncode != 0:
            print("  [aviso] No se pudieron actualizar los rankings; se conserva el archivo anterior.")
    except Exception as e:
        print(f"  [aviso] No se pudieron actualizar los rankings ({e}); se conserva el archivo anterior.")


if __name__ == "__main__":
    main()
    if "--sin-rankings" not in sys.argv[1:]:
        actualizar_rankings()
