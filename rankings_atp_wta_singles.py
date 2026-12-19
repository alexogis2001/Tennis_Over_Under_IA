#!/usr/bin/env python3
"""Descarga los rankings ATP y WTA (singles) y los guarda en data/raw/rankings_atp_wta_singles.csv.

USO (desde la carpeta del proyecto):
  python rankings_atp_wta_singles.py          -> descarga con el navegador oculto
  python rankings_atp_wta_singles.py --ver    -> muestra el navegador (para depurar)

Requisitos (una sola vez):  pip install playwright   y   playwright install chromium
Normalmente no se corre solo: lo llama descargar_datos.py. Si la descarga sale incompleta, el CSV anterior se conserva.
"""
from pathlib import Path
import re
import time
import pandas as pd

ATP_URL = "https://www.atptour.com/es/rankings/singles?rankRange=1-5000"
WTA_URL = "https://www.wtatennis.com/rankings/singles"


def formatear_jugador(nombre_raw: str) -> str:
    """Convierte a 'Apellido I.' sin coma (ej. 'Joanna Garland' -> 'Garland J.').

    También entiende 'Y. Zeng' (inicial primero) y quita restos de movimiento de ranking
    pegados al nombre (ej. '3 A. Mujakic', '- Y. Zeng').
    """
    texto = re.sub(r"\s+", " ", (nombre_raw or "")).strip()
    if not texto:
        return ""

    # Quita códigos de país de 3 mayúsculas pegados al nombre
    texto = re.sub(r"\b[A-Z]{3}\b", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip()

    if "," in texto:
        apellido, nombres = [p.strip() for p in texto.split(",", 1)]
        tokens_nom = nombres.split()
        if apellido and tokens_nom:
            return f"{apellido.title()} {tokens_nom[0][0].upper()}."
        return apellido.title()

    tokens = texto.split()
    # Quita, al inicio o al final, los tokens que solo son movimiento de ranking: '-', '3', '+2', '▲', '▼'
    while len(tokens) > 1 and re.fullmatch(r"[\d+\-.▲▼]+", tokens[-1]):
        tokens.pop()
    while len(tokens) > 1 and re.fullmatch(r"[\d+\-.▲▼]+", tokens[0]):
        tokens.pop(0)
    if len(tokens) == 1:
        return tokens[0].title()

    # 'Y. Zeng' -> la inicial viene primero
    if re.fullmatch(r"[A-Za-z]\.", tokens[0]):
        return f"{' '.join(tokens[1:]).title()} {tokens[0][0].upper()}."

    inicial = tokens[0][0].upper()
    apellido = " ".join(tokens[1:]).title()
    return f"{apellido} {inicial}."


def limpiar_numero(valor: str):
    if not valor:
        return None
    limpio = re.sub(r"[^\d]", "", str(valor))
    return int(limpio) if limpio else None


def limpiar_ranking(valor: str):
    """Puesto del ranking: SOLO el primer número de la celda.

    La celda del ranking trae también el movimiento (flecha + cambio), p. ej. '44 1'.
    Antes se juntaban todos los dígitos y salía 441 en vez de 44.
    """
    m = re.search(r"\d+", str(valor or ""))
    return int(m.group()) if m else None


def cortar_en_reinicio(df: pd.DataFrame) -> pd.DataFrame:
    """La página de ATP trae una segunda tabla después del ranking (los puestos reinician).
    Nos quedamos solo con las filas hasta que el puesto baja por primera vez."""
    if df.empty:
        return df
    baja = df.index[df["Ranking"].diff() < 0]
    return df.iloc[: df.index.get_loc(baja[0])] if len(baja) else df


def cargar_todo_wta(page, max_clics: int = 120) -> None:
    sin_cambios = 0
    selector_filas = "table tbody tr"

    for clic_num in range(1, max_clics + 1):
        antes = page.locator(selector_filas).count()
        if antes == 0:
            antes = page.evaluate("""() => {
                return Array.from(document.querySelectorAll("a, div, li")).filter(el => {
                    const t = (el.innerText || "").trim();
                    return t.length > 10 && t.length < 300 && /\\b\\d{1,2},\\d{3}\\b/.test(t);
                }).length;
            }""")

        boton = page.get_by_role("button", name=re.compile(r"load\s*more", re.I))
        if boton.count() == 0:
            boton = page.locator("button, a, [role='button']").filter(
                has_text=re.compile(r"^\s*load\s*more\s*$", re.I)
            )

        if boton.count() == 0 or not boton.first.is_visible():
            break

        try:
            boton.first.scroll_into_view_if_needed(timeout=8000)
            page.wait_for_timeout(350)
            try:
                boton.first.click(timeout=6000)
            except Exception:
                boton.first.evaluate("el => el.click()")
        except Exception:
            break

        crecio = False
        for _ in range(12):
            page.wait_for_timeout(1000)
            ahora = page.locator(selector_filas).count()
            if ahora == 0:
                ahora = page.evaluate("""() => {
                    return Array.from(document.querySelectorAll("a, div, li")).filter(el => {
                        const t = (el.innerText || "").trim();
                        return t.length > 10 && t.length < 300 && /\\b\\d{1,2},\\d{3}\\b/.test(t);
                    }).length;
                }""")
            if ahora > antes:
                crecio = True
                break

        if crecio:
            sin_cambios = 0
            if clic_num % 10 == 0 or clic_num <= 3:
                print(f"WTA clic #{clic_num}: elementos {antes} -> {ahora}")
        else:
            sin_cambios += 1
            if sin_cambios >= 3:
                break


def extraer_atp(page, aceptar=lambda: None) -> pd.DataFrame:
    page.goto(ATP_URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    aceptar()
    page.wait_for_selector("table tbody tr", state="attached", timeout=60000)

    raw_rows = page.evaluate("""() => {
        return Array.from(document.querySelectorAll("table tbody tr"))
            .map(tr => Array.from(tr.children)
                .filter(el => el.tagName === "TD")
                .map(td => (td.textContent || "").trim().replace(/\\s+/g, " "))
                .filter(Boolean)
            )
            .filter(cells => cells.length >= 3);
    }""")

    registros = []
    for cells in raw_rows:
        ranking = limpiar_ranking(cells[0])
        jugador = ""
        for c in cells[1:]:
            if not re.fullmatch(r"[\d,.\s+-]+", c) and not re.fullmatch(r"[A-Z]{3}", c.strip()):
                jugador = formatear_jugador(c)
                break

        puntos = None
        for c in reversed(cells):
            num = limpiar_numero(c)
            if num is not None and num != ranking:
                puntos = num
                break

        if ranking is not None and jugador and puntos is not None:
            registros.append(
                {"Circuito": "ATP", "Ranking": ranking, "Jugador": jugador, "Puntos": puntos}
            )

    df = pd.DataFrame(registros, columns=["Circuito", "Ranking", "Jugador", "Puntos"])
    df = df.drop_duplicates(subset=["Circuito", "Ranking", "Jugador"]).reset_index(drop=True)
    return cortar_en_reinicio(df)


def extraer_wta(page, carpeta_script: Path, aceptar=lambda: None) -> pd.DataFrame:
    page.goto(WTA_URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)
    aceptar()
    cargar_todo_wta(page)

    filas = page.evaluate("""() => {
        // 1) Si existe tabla clásica con filas tr
        const trs = Array.from(document.querySelectorAll("table tbody tr"));
        if (trs.length > 0) {
            return trs.map(tr => {
                const tds = Array.from(tr.children).filter(el => el.tagName === "TD");
                if (tds.length >= 3) {
                    return tds.map(td => (td.innerText || td.textContent || "").trim().replace(/\\s+/g, " "));
                }
                return [(tr.innerText || "").trim()];
            });
        }

        // 2) Filas tipo grid/tarjeta: busca nodos que contengan enlace a /players/ o nombre + puntos
        const candidates = Array.from(document.querySelectorAll("a[href*='/players/']")).map(a => {
            let row = a.closest("[class*='row'], [class*='item'], [class*='card'], li, tr") || a.parentElement;
            for (let i = 0; i < 4 && row; i++) {
                const txt = (row.innerText || "").trim();
                if (/\\b\\d{1,4}\\b/.test(txt) && txt.length < 400) break;
                row = row.parentElement;
            }
            const nombre = (a.innerText || a.textContent || "").trim().replace(/\\s+/g, " ");
            const textoFila = row ? (row.innerText || "").trim() : nombre;
            return { nombre, textoFila };
        });

        return candidates;
    }""")

    registros = []

    for item in filas:
        if isinstance(item, list):
            # Modo tabla
            limpios = [x for x in item if x]
            if len(limpios) < 3:
                continue
            ranking = limpiar_ranking(limpios[0])
            jugador = ""
            for c in limpios[1:]:
                if not re.fullmatch(r"[\d,.\s+\-▲▼]+", c) and not re.fullmatch(r"[A-Z]{3}", c.strip()):
                    jugador = formatear_jugador(c)
                    break
            puntos = None
            for c in reversed(limpios):
                if c in {"+", "-"}:
                    continue
                val = limpiar_numero(c)
                if val is not None and val != ranking:
                    puntos = val
                    break
            if ranking is not None and jugador and puntos is not None:
                registros.append({"Circuito": "WTA", "Ranking": ranking, "Jugador": jugador, "Puntos": puntos})
        else:
            # Modo tarjeta/enlace a /players/
            nombre = (item.get("nombre") or "").strip()
            texto = (item.get("textoFila") or "").strip()
            if not nombre or len(nombre.split()) < 2:
                continue

            lineas = [l.strip() for l in texto.splitlines() if l.strip()]
            # Ranking: primer número entero de 1..4 dígitos antes del nombre
            ranking = None
            for l in lineas:
                if re.fullmatch(r"\d{1,4}", l):
                    ranking = int(l)
                    break

            # Puntos: busca números al final (ignorando '+' y '-')
            nums = []
            for l in reversed(lineas):
                if l in {"+", "-"}:
                    continue
                if re.fullmatch(r"\d{1,3}(?:,\d{3})*|\d+", l):
                    nums.append((l, limpiar_numero(l)))

            puntos = None
            for raw_n, val in nums:
                if "," in raw_n and val is not None:
                    puntos = val
                    break
            if puntos is None and nums:
                puntos = nums[0][1]

            if ranking is not None and puntos is not None:
                registros.append(
                    {
                        "Circuito": "WTA",
                        "Ranking": ranking,
                        "Jugador": formatear_jugador(nombre),
                        "Puntos": puntos,
                    }
                )

    df = pd.DataFrame(registros, columns=["Circuito", "Ranking", "Jugador", "Puntos"])
    df = df.drop_duplicates(subset=["Circuito", "Ranking", "Jugador"]).reset_index(drop=True)
    df = cortar_en_reinicio(df)

    if df.empty:
        debug_path = carpeta_script / "wta_debug.txt"
        debug_path.write_text(str(filas[:30]), encoding="utf-8")
        print(f"Aviso: WTA quedó vacío; muestra guardada en {debug_path}")

    return df


def aceptar_cookies(page) -> None:
    """Cierra el aviso de cookies si aparece (a veces tapa o frena la carga de la tabla)."""
    for sel in ("#onetrust-accept-btn-handler", "button:has-text('Accept All')", "button:has-text('Aceptar')"):
        try:
            boton = page.locator(sel).first
            if boton.count() and boton.is_visible():
                boton.click(timeout=3000)
                page.wait_for_timeout(500)
                return
        except Exception:
            pass


def guardar_depuracion(page, nombre: str, carpeta: Path) -> None:
    """Deja captura y HTML de lo que vio el navegador, para entender por qué falló (p. ej. bloqueo anti-bots)."""
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(carpeta / f"{nombre}.png"), full_page=False)
        (carpeta / f"{nombre}.html").write_text(page.content()[:500000], encoding="utf-8")
        print(f"  Depuración guardada en {carpeta / nombre}.png/.html (título: {page.title()!r})")
    except Exception as e:
        print(f"  No se pudo guardar depuración: {e}")


def con_reintentos(context, nombre: str, extraer, carpeta: Path, intentos: int = 3) -> pd.DataFrame:
    """Corre extraer(page) con una página nueva en cada intento. Si todos fallan devuelve un DataFrame vacío."""
    for n in range(1, intentos + 1):
        page = context.new_page()
        try:
            aceptar = lambda: aceptar_cookies(page)
            df = extraer(page, aceptar)
            if not df.empty:
                return df
            print(f"  {nombre}: intento {n}/{intentos} sin filas")
        except Exception as e:
            print(f"  {nombre}: intento {n}/{intentos} falló: {str(e).splitlines()[0][:150]}")
            if n == intentos:
                guardar_depuracion(page, f"{nombre.lower()}_error", carpeta)
        finally:
            page.close()
        time.sleep(3 * n)
    return pd.DataFrame(columns=["Circuito", "Ranking", "Jugador", "Puntos"])


def scrape_atp_y_wta(headless: bool = True) -> pd.DataFrame:
    """ATP y WTA se descargan por separado: si una falla, la otra se conserva (main completa la que falte)."""
    from playwright.sync_api import sync_playwright  # import aquí: el resto del archivo funciona sin Playwright

    carpeta_script = Path(__file__).resolve().parent
    carpeta_debug = carpeta_script / "rankings_debug"
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            viewport={"width": 1366, "height": 900},
        )
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")

        df_atp = con_reintentos(context, "ATP", lambda page, ok: extraer_atp(page, ok), carpeta_debug)
        df_wta = con_reintentos(context, "WTA", lambda page, ok: extraer_wta(page, carpeta_script, ok), carpeta_debug)

        browser.close()

    print(f"Filas limpias ATP: {len(df_atp)} | WTA: {len(df_wta)}")
    return pd.concat([df_atp, df_wta], ignore_index=True)


# Mínimo de filas para dar por buena una descarga (si trae menos, no se reemplaza el CSV anterior)
MINIMO_ATP = 1000
MINIMO_WTA = 500


def guardar_rankings(df: pd.DataFrame, ruta: Path) -> None:
    """Guarda el CSV solo si la descarga salió completa; si no, deja el anterior intacto."""
    n_atp = int((df["Circuito"] == "ATP").sum())
    n_wta = int((df["Circuito"] == "WTA").sum())
    if n_atp < MINIMO_ATP or n_wta < MINIMO_WTA:
        raise RuntimeError(
            f"descarga incompleta (ATP {n_atp}, WTA {n_wta}; mínimo {MINIMO_ATP} y {MINIMO_WTA}). "
            "No se cambió el CSV anterior."
        )
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    df.to_csv(temporal, index=False, encoding="utf-8-sig")
    temporal.replace(ruta)


def main(headless: bool = True) -> int:
    base = Path(__file__).resolve().parent
    ruta_salida = base / "data" / "raw" / "rankings_atp_wta_singles.csv"
    try:
        df_nuevo = scrape_atp_y_wta(headless=headless)
        # Si un circuito no se pudo descargar, se conserva el que ya había (con aviso)
        previo = pd.read_csv(ruta_salida, encoding="utf-8-sig") if ruta_salida.exists() else None
        partes, nuevos_ok = [], 0
        for circ, minimo in (("ATP", MINIMO_ATP), ("WTA", MINIMO_WTA)):
            nuevo = df_nuevo[df_nuevo["Circuito"] == circ]
            if len(nuevo) >= minimo:
                partes.append(nuevo)
                nuevos_ok += 1
            elif previo is not None and (previo["Circuito"] == circ).sum() >= minimo:
                print(f"  [aviso] {circ}: descarga incompleta ({len(nuevo)} filas); se conserva el {circ} anterior.")
                partes.append(previo[previo["Circuito"] == circ])
            else:
                partes.append(nuevo)
        df_final = pd.concat(partes, ignore_index=True)
        if nuevos_ok == 0:
            raise RuntimeError("no se pudo descargar ningún ranking; se conserva el archivo anterior sin cambios")
        guardar_rankings(df_final, ruta_salida)
    except Exception as e:
        print(f"[ERROR] Rankings: {e}")
        return 1
    print(f"Total guardados: {len(df_final)} -> {ruta_salida}")
    return 0


if __name__ == "__main__":
    import sys

    import os

    visible = "--ver" in sys.argv or os.environ.get("RANKINGS_VISIBLE") == "1"
    sys.exit(main(headless=not visible))
