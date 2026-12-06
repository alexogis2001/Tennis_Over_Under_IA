#!/usr/bin/env python3
"""Paso 2 - Entrena un modelo por cada combinación Best of x Superficie y exporta modelos/calculadora/modelo_<liga>.json.

Uso: python src/calculadora/entrenar_modelos.py [atp|wta]     (sin argumento = las dos)

Cada modelo (Gradient Boosting) predice los juegos esperados. Luego los partidos históricos se agrupan
por juegos esperados (predicciones out-of-fold) y se guarda la distribución REAL de juegos de cada grupo:
de ahí sale P(Over/Under) para cualquier línea. Combinaciones con menos de 400 partidos usan un modelo
general del Best of correspondiente (fallback).
"""
import json
import sys
import numpy as np
from comun import cargar, gbm, oof_mu, make_hists, arboles_a_json, FEATS, SUPERFICIES, modelo

def entrenar(liga):
    MOD = modelo(liga)
    df = cargar(liga)
    print(f"Partidos: {len(df)}  ({df['Date'].min().date()} a {df['Date'].max().date()})")
    MOD.parent.mkdir(parents=True, exist_ok=True)

    salida = {"features": FEATS, "groups": {}, "fallback": {},
              "meta": {"n": int(len(df)), "desde": str(df["Date"].min().date()), "hasta": str(df["Date"].max().date())}}


    def hist_json(bins, g0, g1):
        return [{"mu": round(float(b[0]), 3), "n": int(len(b[1])),
                 "c": np.bincount(b[1].astype(int), minlength=g1 + 1)[g0:g1 + 1].tolist()} for b in bins]


    for bo in [int(b) for b in sorted(df["Best of"].unique())]:
        d_bo = df[df["Best of"] == bo]
        # modelo general del Best of (con superficie como variable) -> respaldo
        cols = FEATS + SUPERFICIES
        Xf, yf = d_bo[cols], d_bo["TotalGames"]
        mf = gbm().fit(Xf, yf)
        bins_f = make_hists(oof_mu(Xf, yf), yf.values, 12 if bo == 3 else 8)
        g0, g1 = int(yf.min()), int(yf.max())
        salida["fallback"][str(bo)] = {"g0": g0, "init": float(mf.init_.constant_[0][0]), "lr": mf.learning_rate,
                                       "trees": arboles_a_json(mf), "bins": hist_json(bins_f, g0, g1)}
        for surf in SUPERFICIES:
            d = d_bo[d_bo["Surface"] == surf]
            n = len(d)
            clave = f"{bo}_{surf}"
            if n < 400:
                salida["groups"][clave] = {"n": n, "useFallback": True}
                print(f"BO{bo} {surf:6s} n={n:6d} -> modelo general (muestra chica)")
                continue
            X, y = d[FEATS], d["TotalGames"]
            mu = oof_mu(X, y, k=5 if n > 1500 else 3)
            m = gbm().fit(X, y)
            nb = 10 if n > 3000 else (6 if n > 1200 else 4)
            g0, g1 = int(y.min()), int(y.max())
            salida["groups"][clave] = {
                "n": n, "useFallback": False, "g0": g0,
                "init": float(m.init_.constant_[0][0]), "lr": m.learning_rate, "trees": arboles_a_json(m),
                "bins": hist_json(make_hists(mu, y.values, nb), g0, g1),
                "imp": dict(zip(FEATS, [round(float(v), 4) for v in m.feature_importances_])),
                "mean": round(float(y.mean()), 2)}
            print(f"BO{bo} {surf:6s} n={n:6d} OK")

    with open(MOD, "w") as f:
        json.dump(salida, f, separators=(",", ":"))
    print(f"\nGuardado: {MOD}  ({MOD.stat().st_size // 1024} KB)")



if __name__ == "__main__":
    for l in [a.lower() for a in sys.argv[1:]] or ["atp", "wta"]:
        print(f"\n===== {l.upper()} =====")
        entrenar(l)
