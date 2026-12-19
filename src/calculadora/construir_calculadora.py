#!/usr/bin/env python3
"""Paso 4 - Incrusta modelo_atp.json y modelo_wta.json en la plantilla y genera paginas/calculadora/index.html (página autónoma)."""
import json
from comun import modelo, BASE

M = {l.upper(): json.load(open(modelo(l))) for l in ("atp", "wta")}
plantilla = (BASE / "plantillas" / "calculadora.html").read_text(encoding="utf-8")
html = plantilla.replace("__MODEL_JSON__", json.dumps(M, separators=(",", ":")))
destino = BASE / "paginas" / "calculadora" / "index.html"
destino.write_text(html, encoding="utf-8")
print(f"Generado paginas/calculadora/index.html ({len(html) // 1024} KB) - ábrelo con doble clic en el navegador.")
