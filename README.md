# 🎾 Tenis · Over/Under de juegos (ATP y WTA)

Un solo sitio con 6 apartados. Abre **`index.html`** con doble clic: arriba hay una barra con
**Partido · Predictor · Calculadora · Consulta simple · Segmentos ATP · Segmentos WTA**, y cada apartado se abre dentro del
mismo sitio. No necesita servidor ni internet. Cada apartado también funciona solo, abriendo su `index.html` en `paginas/`.

## Imagen del sitio

El logo (una pelota de tenis sobre fondo azul) aparece como ícono en la pestaña del navegador, en el encabezado del sitio,
en la pantalla de carga y en la portada del informe PDF. Cada página lo declara también por separado, así que se ve igual
si la abres sola. Para cambiarlo, reemplaza los archivos de `assets/` conservando los nombres.

## Captura única: página «Partido»

Escribes los datos del partido **una sola vez** (circuito, superficie, mejor de, ronda, nombres, ranking, puntos y cuota de
cada jugador, línea de juegos y año de inicio) y pulsas **Enviar a todas las páginas**. Al cambiar de apartado ya están llenos
y calculados; si vuelves a enviar otros datos, todas se actualizan. El último partido se recuerda al cerrar y abrir el sitio.

| Apartado | Qué hace con el partido enviado |
|---|---|
| Predictor | Llena todos los campos y calcula (total esperado, H2H, últimos 5 partidos...) |
| Calculadora | Llena todos los campos y calcula Over/Under de tu línea |
| Consulta simple | Marca circuito, superficie, mejor de y ronda, y pone la línea y el año |
| Segmentos ATP / WTA | Marca superficie, mejor de, ronda, año y línea, y selecciona los segmentos que armaste en «Partido» |

**Segmentos de partidos parecidos.** En «Partido» se muestran las 6 listas de segmentos del circuito elegido (ranking J1/J2,
puntos J1/J2, cuota J1/J2; J1 = favorito = cuota más baja, J2 = rival; sin selección = todos). Con la casilla
**«Buscar partidos parecidos»** activada, cada lista se llena sola con el segmento que le corresponde a los datos que escribes
(si cambias un dato, se recalcula). Puedes agregar o quitar rangos a mano, o pulsar «Limpiar segmentos». Esa selección es la
que llega a Segmentos ATP / WTA; la página del otro circuito avisa que el partido es de otra liga.

**Informe en PDF.** El botón **«Descargar informe en PDF»** arma un solo documento con la portada del partido y el desglose de
Predictor, Calculadora, Consulta simple y Segmentos (del circuito elegido), con el mismo aspecto que cada página y en tema claro.
Se abre el cuadro de impresión del navegador: elige **«Guardar como PDF»**. (La lista de partidos de Segmentos sale con los
más recientes que la página muestra; para ver más, «Mostrar más» en la página.)

- El Predictor y la Calculadora solo calculan cuando están ranking, puntos, cuotas y línea; las consultas usan lo que haya.
- Cada página recibe los datos con un mensaje del sitio principal; si abres una página sola desde `paginas/`, funciona como antes,
  pero sin recibir datos de «Partido».

## Registro de apuestas (pestaña dentro de «Partido»)

Tabla con las 30 columnas de tu hoja, en el mismo orden (N° de la Apuesta … Comentarios) más una columna de acciones.

- **Cómo se llena.** Capturas el partido, abres «Registro de apuestas» y pulsas **«Traer del partido y de los modelos»**:
  trae el nombre, superficie, mejor de, cuotas y línea, y consulta al Predictor (total esperado), a la Calculadora (Over/Under %)
  y a Segmentos del circuito (Over/Under %). Después solo escribes los momios de la casa, el lado (Over/Under) y el monto.
- **Al terminar el partido.** Botón **Resultado** de la fila: escribes el total de juegos real y se calcula solo si fue
  Ganada, Perdida o Push, la ganancia o pérdida, y si acertó cada modelo.
- **Cálculos.** Ganancia posible = monto × (momio − 1) (momios decimales). Ganancia/Pérdida: ganada = ganancia posible,
  perdida = −monto, push o pendiente = $ 0. Año, Mes, Semana (como WEEKNUM de Excel) y Día salen de la fecha.
  «Resultado de los 3 Modelos» muestra el consenso (ej. Over 2/3) y el lado de cada modelo con ✔/✘ cuando ya hay resultado.
- **Resumen** (filtrable por mes y por resultado): ganadas, perdidas, pendientes, % de aciertos, apostado, ganancia/pérdida,
  ROI y aciertos por modelo.
- **Datos.** Se guardan en el navegador (en el sitio principal) y sobreviven al cerrarlo. Para no perderlos hay **CSV (Excel)**,
  **Copiar para Excel** y **Respaldo (.json)** con su opción de cargarlo de nuevo.

## Consultar ranking y puntos (página «Partido»)

Debajo de Jugador 1 y Jugador 2 está el botón **«Consultar ranking y puntos»**. Escribe el nombre de cada jugador (como en la
base, ej. `Munar J.`; también acepta `Jaume Munar`, `J. Munar` o solo el apellido si es único; al escribir salen sugerencias)
y pulsa el botón: busca en el ranking del circuito elegido y llena **Ranking** y **Puntos**, y recalcula los segmentos.
Si un jugador no está, lo avisa y lo capturas a mano (los datos que pusiste a mano no se borran). Muestra la fecha de los rankings.

Los rankings salen de `data/raw/rankings_atp_wta_singles.csv`. `python descargar_datos.py` los descarga junto con los datasets
(necesita `pip install playwright` y `playwright install chromium`, una vez; con `--sin-rankings` se omiten; si falla solo avisa y
conserva el archivo anterior) y `python actualizar_datos.py` los prepara (`src/preparar_rankings.py` → `paginas/captura/rankings.js`,
`data/processed/rankings_limpio.csv`). Repara puestos mal pegados a la flecha de movimiento (WTA 44 salía 441) y descarta la
segunda tabla que trae la página de ATP.

## Datos

Todo parte de **las mismas dos bases** (`data/raw/`):
`DATASET_APUESTAS_TENNIS_-_Data_ATP.csv` y `DATASET_APUESTAS_TENNIS_-_Data_WTA.csv` (ATP hasta el 22/11/2026 y WTA hasta el 15/11/2026).

| Apartado | ATP | WTA | Qué hace |
|---|---|---|---|
| Partido (captura) | ✅ | ✅ | Una sola captura que alimenta a las demás páginas |
| Predictor | ✅ | ✅ | Total esperado, prob. Over/Under, últimos 5 partidos, H2H, análisis por jugador, partidos similares |
| Calculadora | ✅ | ✅ | Prob. Over/Under para tu línea; un modelo por circuito × Best of × superficie |
| Consulta simple | ✅ | ✅ | Histórico filtrado por circuito, año, superficie, mejor de y ronda |
| Segmentos ATP / WTA | ✅ | ✅ | Filtros por segmentos de ranking, puntos y cuotas; lista de partidos |

El Predictor, la Calculadora y la Consulta simple traen un selector de circuito (ATP / WTA). La WTA solo juega a 3 sets.

## Cómo se limpian los datos

1. **Limpieza común** (`src/preparar_bases.py` → `data/processed/<liga>_base.csv`), igual para todas las páginas:
   sin duplicados exactos (la temporada 2022 de ATP venía repetida: 2,632 filas), solo partidos *Completed* (sin retiros),
   fecha válida desde el 2000, Best of válido (ATP 3 o 5; WTA 3) y total de juegos igual a la suma de los sets.
   El detalle paso a paso está en `reports/bases_log.csv`.
2. **Filtros propios de cada herramienta** (porque necesitan datos distintos):

| Herramienta | Exige además | ATP | WTA |
|---|---|---|---|
| Base común | — | 69,168 | 45,998 |
| Predictor | superficie conocida (el modelo usa ranking, puntos y cuotas cuando existen) | 69,168 | 45,968 |
| Calculadora | cuotas válidas, ranking y puntos | 52,763 | 45,454 |
| Consulta simple | cuotas y ranking, ronda conocida | 61,033 | 43,989 |
| Segmentos | partido terminado con marcador válido | 69,165 | 45,994 |

Por eso, con los mismos filtros, la Calculadora y la Consulta simple pueden dar porcentajes ligeramente distintos:
no cuentan exactamente los mismos partidos.

## Estructura

```
tenis_unificado/
├── index.html                  Sitio con la barra de apartados
├── descargar_datos.py          Baja los datasets de Google Sheets y los rankings
├── rankings_atp_wta_singles.py Descarga rankings ATP/WTA (Playwright) → data/raw/rankings_atp_wta_singles.csv
├── actualizar_datos.py         Script para actualizar todo después de reemplazar los CSV
├── README.md · requirements.txt
├── assets/                     hub.css y logo (logo.svg, logo-512.png, favicon-32.png, favicon.ico, apple-touch-icon.png)
├── paginas/                    Lo que se abre en el navegador
│   ├── captura/                        Página «Partido»: index.html + segmentos_atp.js / segmentos_wta.js (generados)
│   ├── predictor/index.html            (generado, autónomo)
│   ├── calculadora/index.html          (generado, autónomo)
│   ├── consulta-simple/                index.html + js/ (data.js generado)
│   └── consulta-segmentos/             atp/ + wta/ + assets/ + data/ (atp.js, wta.js generados)
├── plantillas/                 predictor.html y calculadora.html (diseño y lógica, con marcadores de datos)
├── modelos/
│   ├── calculadora/modelo_atp.json, modelo_wta.json
│   └── predictor/model_atp.json, model_wta.json, matches_atp.json, matches_wta.json
├── data/
│   ├── raw/                    Los dos CSV originales
│   └── processed/              <liga>_base.csv, <liga>_limpio.csv (calculadora), partidos_limpios.csv (consulta simple)
├── src/
│   ├── preparar_bases.py       Paso 0: limpieza común
│   ├── preparar_rankings.py    Rankings para el botón «Consultar ranking» (genera paginas/captura/rankings.js)
│   ├── comun_datos.py          Lector común de las bases
│   ├── construir_todo.py       Atajo para regenerar todo
│   ├── calculadora/            limpiar_datos, entrenar_modelos, validar_modelos, construir_calculadora, comun
│   ├── predictor/              entrenar_modelo, construir_pagina
│   └── consultas/              preparar_consulta_simple, preparar_consulta_segmentos
├── reports/                    bases_log.csv, limpieza_calculadora_log.csv, validacion_atp.txt, validacion_wta.txt, notas_consulta_segmentos.md
└── legacy/tenis_over_under_v1.py   Script antiguo (ya no se usa)
```

## Cómo actualizar con partidos nuevos

1. Corre `python descargar_datos.py`: baja las pestañas Data_ATP y Data_WTA de Google Sheets y reemplaza los dos CSV de
   `data/raw/`. (El flujo «Actualizar datos» de GitHub Actions ya lo hace solo.)
2. Con `pip install -r requirements.txt` hecho una vez, corre desde la carpeta del proyecto:

```bash
python actualizar_datos.py            # revisa los CSV, limpia, reentrena y reconstruye todo (varios minutos)
python actualizar_datos.py --rapido   # solo limpia y actualiza las consultas (segundos); Predictor y Calculadora no ven lo nuevo
python actualizar_datos.py --revisar  # solo revisa los CSV, no cambia nada
```

Los datos limpios quedan en `data/processed/`. (`src/construir_todo.py` sigue disponible como opción avanzada.)

## Notas de los modelos

- **Enfoque**: Gradient Boosting predice los juegos esperados de un partido; los partidos históricos con juegos esperados
  parecidos dan la probabilidad Over/Under real. La Calculadora entrena un modelo por circuito, Best of y superficie.
- **Validación fuera de muestra** (`reports/validacion_*.txt`, entrena con el 80 % más antiguo y prueba con el 20 % más reciente):
  - ATP Best of 5: mejora clara (error medio ~7.3-7.5 juegos contra ~7.7-7.9 de usar solo el promedio).
  - ATP Best of 3: mejora mínima (~5.0 contra ~5.0). En Grass Best of 3 no supera al promedio.
  - WTA Best of 3: mejora pequeña pero consistente en Hard y Clay (~4.8 contra ~4.9-4.8); en Grass es casi igual al promedio.
  - Agregar la ronda no mejora el modelo en ninguno de los dos circuitos.
- **Muestras chicas**: ATP Best of 5 en Carpet (4 partidos) y WTA Carpet (160) usan un modelo general en lugar de uno propio.
- **Predictor**: el nombre del jugador es opcional y debe escribirse como en la base (ej. `Munar J.`, `Swiatek I.`).
- **Segmentos**: J1 = favorito (menor cuota; sin cuotas, mejor ranking) y J2 = rival. Reglas y formato de `data/*.js` en
  `reports/notas_consulta_segmentos.md`.

Es estadística descriptiva histórica y no garantiza resultados. Los retiros están excluidos: si ocurre uno,
la casa puede resolver la apuesta distinto.
