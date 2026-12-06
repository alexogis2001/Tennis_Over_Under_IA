# Consulta Over/Under · Tenis (ATP y WTA)

Páginas estáticas para consultar, con base en el histórico, qué porcentaje de partidos
terminó Over o Under en una línea de juegos, filtrando por segmentos.

## Estructura

```
consulta_tenis/
├── index.html              Inicio con enlaces a ATP y WTA
├── atp/index.html          Página ATP
├── wta/index.html          Página WTA
├── assets/
│   ├── css/style.css       Estilos (compartidos, claro/oscuro automático)
│   └── js/app.js           Lógica de filtros, resultados, desglose y lista (compartida)
├── data/
│   ├── atp.js              Datos ATP ya procesados (generado)
│   └── wta.js              Datos WTA ya procesados (generado)
├── scripts/
│   └── build_data.py       Regenera data/*.js desde los CSV
└── README.md
```

## Cómo usarlo

Abre `index.html` en el navegador (doble clic). No necesita servidor ni internet.

## Cómo actualizar los datos

Con Python, pandas y numpy instalados:

```
python scripts/build_data.py atp "DATASET_APUESTAS_TENNIS_-_Data_ATP.csv"
python scripts/build_data.py wta "DATASET_APUESTAS_TENNIS_-_Data_WTA.csv"
```

Cada comando reescribe `data/atp.js` o `data/wta.js`. Las páginas no cambian.

## Reglas de limpieza de datos

- Solo partidos con `Comment = Completed` (sin retiros ni walkovers).
- ATP: mejor de 3 y 5. WTA: solo mejor de 3.
- Los juegos totales deben coincidir con la suma de los sets (si no, se descarta).
- Juegos totales entre 12 y 90 (ATP) o 60 (WTA).
- Cuotas menores a 1.01 se tratan como sin dato.

## Jugador 1 y Jugador 2

El dataset viene como Ganador/Perdedor, pero antes del partido no se sabe quién gana.
Por eso los segmentos se reorientan: **J1 = favorito** (menor cuota; si no hay cuotas,
mejor ranking) y **J2 = rival**.

## Formato de cada partido en `data/*.js`

`rows[i]` es un arreglo con: 0 superficie, 1 mejor de, 2 ronda, 3 juegos totales, 4 año (2 dígitos),
5-6 segmento ranking J1/J2, 7 segmento dif. ranking, 8-9 segmento puntos J1/J2,
10 segmento dif. puntos, 11-12 segmento cuota J1/J2, 13 segmento dif. cuotas,
14-16 reservados, 17 fecha (AAAAMMDD), 18 torneo, 19 ganador, 20 perdedor, 21 score,
22-23 ranking ganador/perdedor, 24-25 cuota ganador/perdedor.
Los textos de cada índice están en `opts`, `tn` (torneos) y `pl` (jugadores).
