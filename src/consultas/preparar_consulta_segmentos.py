#!/usr/bin/env python3
"""Genera paginas/consulta-segmentos/data/<liga>.js y paginas/captura/segmentos_<liga>.js a partir del CSV de ATP o WTA.

Uso:
  python src/consultas/preparar_consulta_segmentos.py atp   (lee data/processed/atp_base.csv)
  python src/consultas/preparar_consulta_segmentos.py wta   (lee data/processed/wta_base.csv)
Requiere: pandas, numpy
"""
import sys, json, re, os
import pandas as pd, numpy as np

LIGAS = {
    "atp": dict(sets_cols=5, max_games=90, min_year=2000, best_of=[3, 5]),
    "wta": dict(sets_cols=3, max_games=60, min_year=2006, best_of=[3]),
}
SURFACES = ["Hard", "Clay", "Grass", "Carpet", "Greenset"]
ROUNDS = [("1st Round", "1ª ronda"), ("2nd Round", "2ª ronda"), ("3rd Round", "3ª ronda"),
          ("4th Round", "4ª ronda"), ("Round Robin", "Round Robin"), ("Quarterfinals", "Cuartos"),
          ("Semifinals", "Semifinal"), ("The Final", "Final"), ("Third Place", "Tercer puesto")]
SEG = ["W_Rank_Segment", "L_Rank_Segment", "Diference_W_Rank_Vs_L_Rank_Segment",
       "W_Pts_Segment", "L_Pts_Segment", "Diference_W_Pts_Vs_L_Pts_Segment",
       "Odd_W_Segment", "Odd_L_Segment", "Diference_Odd_W_Vs_Odd_L_Segment"]

def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", ".").str.strip(), errors="coerce")

def clean(v):
    return "Sin dato" if pd.isna(v) or str(v).startswith("#") else str(v).strip().replace("-", "–")

def key(v):
    if v == "Sin dato": return 1e12
    n = float(re.findall(r"[\d.]+", v.replace(",", ""))[0])
    return 1e9 + n if v.startswith("Más") else n

def nn(x):
    return None if pd.isna(x) else (int(x) if float(x).is_integer() else round(float(x), 2))

def main(liga, csv):
    P = LIGAS[liga]
    df = pd.read_csv(csv, low_memory=False)
    for c in ["Day", "Month", "Year"]: df[c] = pd.to_numeric(df[c], errors="coerce")
    # Solo partidos completados, con fecha válida, mejor de 3 (WTA) o de 3 y 5 (ATP)
    df = df[(df.Comment == "Completed") & df.Best_Of.isin(P["best_of"]) & df.Year.between(P["min_year"], 2100)
            & df.Day.notna() & df.Month.notna()]
    for c in ["W_Rank", "L_Rank", "Odd_W", "Odd_L"]: df[c] = num(df[c])
    # Juegos totales deben coincidir con la suma de los sets
    g = 0
    for i in range(1, P["sets_cols"] + 1):
        g = g + num(df[f"W{i}_Set"]).fillna(0) + num(df[f"L{i}_Set"]).fillna(0)
    df = df[(g == df.Total_Games_In_Sets) & df.Total_Games_In_Sets.between(12, P["max_games"])]
    df.loc[(df.Odd_W < 1.01) | (df.Odd_L < 1.01), ["Odd_W", "Odd_L"]] = np.nan
    for c in SEG: df[c] = df[c].map(clean)

    U = lambda *c: sorted(set().union(*[set(df[x]) for x in c]), key=key)
    opts = [U(SEG[0], SEG[1]), U(SEG[0], SEG[1]), U(SEG[2]), U(SEG[3], SEG[4]), U(SEG[3], SEG[4]),
            U(SEG[5]), U(SEG[6], SEG[7]), U(SEG[6], SEG[7]), U(SEG[8])]
    I = [{v: k for k, v in enumerate(o)} for o in opts]
    surf = [s for s in SURFACES if s in set(df.Surface)]
    rnds = [r for r in ROUNDS if r[0] in set(df.Round)]
    S = {s: i for i, s in enumerate(surf)}; R = {r[0]: i for i, r in enumerate(rnds)}
    tn = sorted(df.Tournament.astype(str).unique()); ti = {v: i for i, v in enumerate(tn)}
    pl = sorted(set(df.Winner.astype(str)) | set(df.Loser.astype(str))); pi = {v: i for i, v in enumerate(pl)}

    rows = []
    for d in df.to_dict("records"):
        ow, ol, rw, rl = d["Odd_W"], d["Odd_L"], d["W_Rank"], d["L_Rank"]
        # J1 = favorito (menor cuota; sin cuotas, mejor ranking)
        if pd.notna(ow) and pd.notna(ol): wf = ow <= ol
        elif pd.notna(rw) and pd.notna(rl): wf = rw <= rl
        else: wf = True
        def par(a, b, i, j):
            x, y = I[i][d[a]], I[j][d[b]]
            return (x, y) if wf else (y, x)
        r1, r2 = par(SEG[0], SEG[1], 0, 1); p1, p2 = par(SEG[3], SEG[4], 3, 4); o1, o2 = par(SEG[6], SEG[7], 6, 7)
        yy, mm, dd = int(d["Year"]), int(d["Month"]), int(d["Day"])
        rows.append([S[d["Surface"]], int(d["Best_Of"]), R[d["Round"]], int(d["Total_Games_In_Sets"]), yy % 100,
                     r1, r2, I[2][d[SEG[2]]], p1, p2, I[5][d[SEG[5]]], o1, o2, I[8][d[SEG[8]]],
                     None, None, None,   # 14-16 reservados
                     yy * 10000 + mm * 100 + dd, ti[str(d["Tournament"])], pi[str(d["Winner"])],
                     pi[str(d["Loser"])], str(d["Score"]).strip().strip('"'),
                     nn(rw), nn(rl), nn(ow), nn(ol)])
    cfg = dict(liga=liga.upper(), surfaces=surf, rounds=[r[1] for r in rnds],
               bestOf=sorted(df.Best_Of.astype(int).unique().tolist()),
               minYear=int(df.Year.min()), range=f"{int(df.Year.min())}–{int(df.Year.max())}")
    BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    out = os.path.join(BASE, "paginas", "consulta-segmentos", "data", f"{liga}.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("window.TENIS_CONFIG=" + json.dumps(cfg, ensure_ascii=False) + ";\n")
        f.write("window.TENIS_DATA=" + json.dumps({"rows": rows, "opts": opts, "tn": tn, "pl": pl},
                                                   separators=(",", ":"), ensure_ascii=False) + ";\n")
    # Opciones de segmento (para la página "Partido"): ranking J1/J2, puntos J1/J2, cuota J1/J2
    sel = {str(i): opts[i] for i in (0, 1, 3, 4, 6, 7)}
    cap = os.path.join(BASE, "paginas", "captura", f"segmentos_{liga}.js")
    with open(cap, "w", encoding="utf-8") as f:
        f.write("window.SEGMENTOS=window.SEGMENTOS||{};window.SEGMENTOS." + liga.upper() + "=" +
                json.dumps(sel, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(liga, len(rows), "partidos ->", out)

if __name__ == "__main__":
    liga = sys.argv[1].lower()
    base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    csv = sys.argv[2] if len(sys.argv) > 2 else os.path.join(base, "data", "processed", f"{liga}_base.csv")
    main(liga, csv)
