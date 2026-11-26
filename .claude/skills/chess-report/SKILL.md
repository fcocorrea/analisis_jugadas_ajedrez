---
name: chess-report
description: Use when producing the written report on a chess player's style of play across one or many analyzed games - strengths, weaknesses, recurring patterns, openings and a training plan. The report is a PDF with charts built by `chess_analyst report-pdf` from the analysis data plus a narrative JSON you write. Triggers on "reporte de juego", "informe", "estilo de juego", "puntos de mejora", "plan de entrenamiento", "reporte en PDF".
---

# Reporte de forma de juego (PDF)

El reporte es un **PDF** con gráficos, tableros de las jugadas clave y texto del entrenador. Se genera en dos partes:

1. **Datos y gráficos: automáticos.** `python -m chess_analyst report-pdf` calcula todo desde `analysis/` (récord, fases, estados de la posición, mapa de calor, momentos caros, aperturas, tableros, advertencias). No calcules ni transcribas cifras de gráficos.
2. **Narrativa: la escribes tú**, como un JSON con el esquema de [references/narrative-schema.md](references/narrative-schema.md). Contiene lo que requiere criterio: resumen, fortalezas, puntos de mejora con ejemplos, plan de entrenamiento y notas.

Salida final: `reports/reporte_<YYYY-MM-DD>.pdf` junto a `reports/reporte_<YYYY-MM-DD>.narrative.json` (la narrativa queda guardada para poder regenerar el PDF).

## Procedimiento del redactor

1. Obtén los datos: `python -m chess_analyst stats <carpeta o JSON> --top 10` (lee la salida) y, para elegir ejemplos, `python -m chess_analyst show <json> --min-class mistake` de las 3–4 partidas con más momentos críticos.
2. Verifica con `python -m chess_analyst probe "<FEN>" --multipv 3 --depth 18` toda explicación táctica que vayas a escribir.
3. Redacta la narrativa JSON. Valídala sin escribir archivos:
   `python -m chess_analyst report-pdf --narrative - --validate-only` (el JSON entra por stdin con un heredoc). Corrige hasta que diga `OK narrativa válida`.
4. Devuelve el JSON como **texto** en un único bloque ```json (un subagente no guarda archivos de reporte). Quien te invocó lo guarda y genera el PDF.

Quien genera el PDF: guarda el JSON en `reports/reporte_<fecha>.narrative.json` y ejecuta
`python -m chess_analyst report-pdf --narrative reports/reporte_<fecha>.narrative.json`.
Si imprime `ERROR de maquetación: la página N ... se pasa por X px`, hay que acortar los textos de esa sección y repetir; el comando devuelve código 1 aunque haya escrito el PDF.

## Reglas de contenido

- **Todo número en un texto debe provenir de `stats`, de un `show` o de `probe`.** No inventes porcentajes, aperturas ni líneas.
- Compara **tasas** (`severe_errors_per_100_moves`), no conteos absolutos, al contrastar fases, colores, piezas o estados.
- Declara el tamaño de muestra en `style_notes` o `warnings` si es chico; con menos de ~5 partidas usa lenguaje de "indicios".
- Máximo 3 puntos de mejora, ordenados por impacto, cada uno con 1–2 ejemplos reales (partida + jugada que el motor marcó como imprecisión, error o error grave). Una debilidad es relevante si es **frecuente** o **costosa** (`critical_moments`).
- Las fortalezas se sostienen con datos: precisión alta en una fase, buen rendimiento con un color, partidas salvadas (`saved_games`), jugadas limpias.
- El plan de entrenamiento debe ser medible: cada tarea con métrica, valor actual (`now`) y meta (`goal`), y plazo.
- Si hay bots mezclados con humanos o ritmos de juego distintos, dilo en `scope_note`/`warnings` (el PDF ya separa los grupos).
- Español siempre, tono de entrenador (ver skill `chess-coaching`).

## Cómo interpretar `stats`

| Campo | Lectura |
|---|---|
| `by_phase` | ¿En qué fase se concentran los errores graves por 100 jugadas? |
| `by_color` | Diferencias de precisión y resultado entre blancas y negras. |
| `by_piece_moved` | Piezas con las que se cometen más errores. |
| `by_position_state` | `advantage` con tasa alta = problema de conversión; `disadvantage` con tasa alta = se hunde bajo presión; `equal` = precisión en posiciones neutras. |
| `tactical_flags` | `allowed_mate`, `loses_material`, `missed_mate`: descuidos tácticos. |
| `time_management` | Errores con poco reloj vs. reloj normal (solo si hay `[%clk]`). |
| `openings` | Qué aperturas rinden (solo si el PGN trae ECO/Opening; si no, el PDF agrupa por primeras jugadas). |
| `blown_wins` / `saved_games` | Partidas ventajosas desperdiciadas vs. posiciones perdidas rescatadas. |
| `games` | Serie cronológica: ¿mejora, empeora o es estable? |
