#!/usr/bin/env python3
"""
Over/Under de total de juegos en tenis (ATP) usando TODAS las variables:
odd1, odd2, rank1, rank2, pts1, pts2, surface, best_of + la linea de la casa.

Uso:
  1) Instalar dependencias:      pip install pandas numpy scikit-learn
  2) Entrenar (y validar):       python tenis_over_under.py train --csv atp_tennis.csv
  3) Predecir un partido:        python tenis_over_under.py predict --line 22.5 --best-of 3 --surface Hard ^
                                     --odd1 1.80 --odd2 2.00 --rank1 15 --rank2 30 --pts1 2200 --pts2 1400
     (en Linux/Mac usa \\ en vez de ^ para partir la linea; o ponlo todo en una sola linea)
     Opcional: --q-over 1.90 --q-under 1.90  para ver el valor esperado (EV) contra las cuotas de la casa.

Como funciona:
  - Total de juegos = suma de todos los juegos del campo Score.
  - El favorito es el jugador con la cuota mas baja (si empatan, el jugador 1).
  - Un modelo Gradient Boosting (uno para Best of 3 y otro para Best of 5) predice los juegos esperados
    con: probabilidad normalizada del favorito, cuotas, rank/puntos del favorito y del rival, diferencias,
    ratio de puntos y superficie.
  - Los partidos historicos se agrupan por juegos esperados (predicciones out-of-fold) y de ahi sale la
    distribucion real de juegos -> P(Over), P(Under) y P(Push) para CUALQUIER linea.
"""
import argparse
import pickle
import re
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import KFold

FEATURES_ALL = ["pFav", "OddFav", "OddDog", "RankFav", "RankDog", "RankDiff",
                "PtsFav", "PtsDog", "PtsRatio", "Clay", "Grass", "Hard", "Carpet"]
FEATURES_ODDS_ONLY = ["pFav", "OddFav", "OddDog"]
SURFACES = ["Clay", "Grass", "Hard", "Carpet"]
N_BINS = {3: 12, 5: 8}
MODEL_FILE = "modelo_tenis.pkl"


# ----------------------------------------------------------------------------- datos
def total_games(score):
    """Suma todos los juegos de un score tipo '6-3 6-7 4-6'. Devuelve NaN si no se puede leer."""
    if not isinstance(score, str):
        return np.nan
    if score.strip() == "05-jul":          # 5-7 mal convertido a fecha por Excel
        score = "5-7"
    total = 0
    for st in score.strip().split():
        m = re.match(r"^(\d+)-(\d+)$", st)
        if not m:
            return np.nan
        total += int(m.group(1)) + int(m.group(2))
    return total


def make_features(odd1, odd2, rank1, rank2, pts1, pts2, surface):
    """Construye el vector de variables (mismo orden que FEATURES_ALL). Acepta escalares o arrays."""
    odd1, odd2 = np.asarray(odd1, float), np.asarray(odd2, float)
    fav1 = odd1 <= odd2
    oF, oD = np.where(fav1, odd1, odd2), np.where(fav1, odd2, odd1)
    rF = np.minimum(500, np.where(fav1, rank1, rank2))
    rD = np.minimum(500, np.where(fav1, rank2, rank1))
    pF, pD = np.where(fav1, pts1, pts2), np.where(fav1, pts2, pts1)
    pfav = (1 / oF) / ((1 / oF) + (1 / oD))
    ratio = np.minimum(50, pF / pD)
    surf = np.asarray(surface)
    cols = {
        "pFav": pfav, "OddFav": oF, "OddDog": oD, "RankFav": rF, "RankDog": rD,
        "RankDiff": rD - rF, "PtsFav": pF, "PtsDog": pD, "PtsRatio": ratio,
        "Clay": (surf == "Clay").astype(int), "Grass": (surf == "Grass").astype(int),
        "Hard": (surf == "Hard").astype(int), "Carpet": (surf == "Carpet").astype(int),
    }
    return pd.DataFrame(cols)[FEATURES_ALL]


def load_data(csv_path):
    df = pd.read_csv(csv_path)
    df["TotalGames"] = df["Score"].apply(total_games)
    df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
    ok = (
        df["TotalGames"].notna() & df["Date"].notna()
        & (df["TotalGames"] <= 100)                       # quita el maraton Isner-Mahut (183 juegos)
        & (df["Odd_1"] > 1) & (df["Odd_2"] > 1)           # -1 = sin cuota
        & (df["Rank_1"] > 0) & (df["Rank_2"] > 0)
        & (df["Pts_1"] > 0) & (df["Pts_2"] > 0)
        & df["Best of"].isin([3, 5])
    )
    df = df[ok].sort_values("Date").reset_index(drop=True)
    X = make_features(df["Odd_1"], df["Odd_2"], df["Rank_1"], df["Rank_2"],
                      df["Pts_1"], df["Pts_2"], df["Surface"])
    return df, X


# ----------------------------------------------------------------------------- modelo
def new_gbm():
    return GradientBoostingRegressor(n_estimators=250, max_depth=3, learning_rate=0.03,
                                     subsample=0.8, min_samples_leaf=60, random_state=0)


def oof_predictions(X, y, k=5):
    out = np.zeros(len(y))
    for tr, te in KFold(k, shuffle=True, random_state=1).split(X):
        out[te] = new_gbm().fit(X.iloc[tr], y.iloc[tr]).predict(X.iloc[te])
    return out


def make_bins(mu, y, n_bins, g_max):
    """Agrupa partidos por juegos esperados y guarda el histograma real de juegos de cada grupo."""
    edges = np.quantile(mu, np.linspace(0, 1, n_bins + 1))
    idx = np.digitize(mu, edges[1:-1])
    bins = []
    for b in range(n_bins):
        m = idx == b
        counts = np.bincount(y[m].astype(int), minlength=g_max + 1)[: g_max + 1]
        bins.append({"mu": float(mu[m].mean()), "n": int(m.sum()), "counts": counts})
    return bins


def mixed_pmf(bundle, mu):
    """Distribucion de juegos para un 'mu' dado (interpolando entre los dos grupos vecinos)."""
    bins = bundle["bins"]
    if mu <= bins[0]["mu"]:
        a = b = 0; t = 0.0
    elif mu >= bins[-1]["mu"]:
        a = b = len(bins) - 1; t = 0.0
    else:
        for i in range(len(bins) - 1):
            if bins[i]["mu"] <= mu <= bins[i + 1]["mu"]:
                a, b = i, i + 1
                t = (mu - bins[i]["mu"]) / (bins[i + 1]["mu"] - bins[i]["mu"])
                break
    pa = bins[a]["counts"] / bins[a]["n"]
    pb = bins[b]["counts"] / bins[b]["n"]
    return (1 - t) * pa + t * pb          # indice = numero de juegos


def line_probs(pmf, line):
    games = np.arange(len(pmf))
    over = pmf[games > line].sum()
    under = pmf[games < line].sum()
    return over, 1 - over - under, under   # over, push, under


def evaluate(df, X):
    """Validacion temporal: entrena con el 80% mas antiguo y prueba en el 20% mas reciente."""
    lines = {3: [19.5, 20.5, 21.5, 22.5, 23.5, 24.5, 25.5], 5: [32.5, 34.5, 36.5, 38.5, 40.5]}
    for bo in (3, 5):
        d = df[df["Best of"] == bo].reset_index(drop=True)
        Xb = X[df["Best of"] == bo].reset_index(drop=True)
        cut = int(len(d) * 0.8)
        print(f"\n=== Best of {bo}: entrena {cut} | prueba {len(d) - cut} (partidos mas recientes) ===")
        for name, feats in (("solo cuotas", FEATURES_ODDS_ONLY), ("todas las variables", FEATURES_ALL)):
            Xtr, Xte = Xb.iloc[:cut][feats], Xb.iloc[cut:][feats]
            ytr, yte = d["TotalGames"].iloc[:cut], d["TotalGames"].iloc[cut:].values
            mu_tr = oof_predictions(Xtr, ytr)
            mu_te = new_gbm().fit(Xtr, ytr).predict(Xte)
            bins = make_bins(mu_tr, ytr.values, N_BINS[bo], int(d["TotalGames"].max()))
            centers = np.array([b["mu"] for b in bins])
            brier, acc = [], []
            for L in lines[bo]:
                p_over = np.array([(np.arange(len(bins[np.abs(centers - m).argmin()]["counts"])) > L)
                                   @ bins[np.abs(centers - m).argmin()]["counts"]
                                   / bins[np.abs(centers - m).argmin()]["n"] for m in mu_te])
                y = (yte > L).astype(float)
                brier.append(((p_over - y) ** 2).mean())
                acc.append(((p_over > 0.5) == (y == 1)).mean())
            mae = np.abs(mu_te - yte).mean()
            print(f"  {name:20s} MAE={mae:.3f} juegos | Brier={np.mean(brier):.4f} | acierto direccion={np.mean(acc):.3f}")


def train(csv_path, out_file, skip_eval=False):
    df, X = load_data(csv_path)
    print(f"Partidos usables: {len(df)}  ({df['Date'].min().date()} a {df['Date'].max().date()})")
    if not skip_eval:
        evaluate(df, X)
    bundles = {}
    for bo in (3, 5):
        mask = (df["Best of"] == bo).values
        Xb, yb = X[mask].reset_index(drop=True), df.loc[mask, "TotalGames"].reset_index(drop=True)
        mu = oof_predictions(Xb, yb)
        model = new_gbm().fit(Xb, yb)
        bundles[bo] = {"model": model, "bins": make_bins(mu, yb.values, N_BINS[bo], int(yb.max())),
                       "n": int(len(yb)), "importances": dict(zip(FEATURES_ALL, model.feature_importances_))}
        print(f"Modelo Best of {bo} entrenado con {len(yb)} partidos.")
    with open(out_file, "wb") as f:
        pickle.dump(bundles, f)
    print(f"\nModelo guardado en {out_file}")


# ----------------------------------------------------------------------------- prediccion
def predict(args):
    with open(args.model, "rb") as f:
        bundles = pickle.load(f)
    b = bundles[args.best_of]
    X = make_features(args.odd1, args.odd2, args.rank1, args.rank2, args.pts1, args.pts2, [args.surface])
    mu = float(b["model"].predict(X)[0])
    pmf = mixed_pmf(b, mu)
    cdf = np.cumsum(pmf)
    q10, q90 = int(np.searchsorted(cdf, 0.10)), int(np.searchsorted(cdf, 0.90))
    over, push, under = line_probs(pmf, args.line)

    fav = 1 if args.odd1 <= args.odd2 else 2
    print(f"\nBest of {args.best_of} | {args.surface} | linea {args.line}")
    print(f"Favorito: jugador {fav} | juegos esperados: {mu:.1f} | rango probable 80%: {q10}-{q90}")
    print(f"P(Over)  = {over:6.1%}\nP(Under) = {under:6.1%}" + (f"\nP(Push)  = {push:6.1%}" if push > 0.001 else ""))
    edge = abs(over - under)
    if edge < 0.06:
        print("Senal: SIN VENTAJA CLARA")
    else:
        conf = "alta" if edge >= 0.30 else "media" if edge >= 0.16 else "baja"
        print(f"Senal: {'OVER' if over > under else 'UNDER'} {args.line} (confianza {conf})")

    print("\nLineas cercanas:")
    print("  linea   Under    Over")
    for d in range(-3, 4):
        l = args.line + d
        o, _, u = line_probs(pmf, l)
        print(f"  {l:5.1f}  {u:6.1%}  {o:6.1%}{'   <--' if d == 0 else ''}")

    if args.q_over or args.q_under:
        print("\nValor esperado por unidad apostada:")
        if args.q_over:
            print(f"  Over  @{args.q_over}: {over * (args.q_over - 1) - under:+.1%}  (cuota justa {1 / max(over, 1e-3):.2f})")
        if args.q_under:
            print(f"  Under @{args.q_under}: {under * (args.q_under - 1) - over:+.1%}  (cuota justa {1 / max(under, 1e-3):.2f})")


def main():
    ap = argparse.ArgumentParser(description="Over/Under de juegos de tenis con todas las variables")
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("train", help="entrena y guarda el modelo")
    t.add_argument("--csv", default="atp_tennis.csv")
    t.add_argument("--out", default=MODEL_FILE)
    t.add_argument("--skip-eval", action="store_true", help="omite la validacion (mas rapido)")

    p = sub.add_parser("predict", help="predice un partido")
    p.add_argument("--model", default=MODEL_FILE)
    p.add_argument("--line", type=float, required=True, help="linea de juegos de la casa, ej. 22.5")
    p.add_argument("--best-of", type=int, choices=[3, 5], required=True)
    p.add_argument("--surface", choices=SURFACES, required=True)
    p.add_argument("--odd1", type=float, required=True)
    p.add_argument("--odd2", type=float, required=True)
    p.add_argument("--rank1", type=float, required=True)
    p.add_argument("--rank2", type=float, required=True)
    p.add_argument("--pts1", type=float, required=True)
    p.add_argument("--pts2", type=float, required=True)
    p.add_argument("--q-over", type=float, help="cuota de la casa para Over (opcional)")
    p.add_argument("--q-under", type=float, help="cuota de la casa para Under (opcional)")

    args = ap.parse_args()
    if args.cmd == "train":
        train(args.csv, args.out, args.skip_eval)
    else:
        predict(args)


if __name__ == "__main__":
    sys.exit(main())
