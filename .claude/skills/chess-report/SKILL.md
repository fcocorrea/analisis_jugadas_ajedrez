---
name: chess-report
description: Use when producing a written report on a chess player's style of play across one or many analyzed games - strengths, weaknesses, recurring patterns, openings and a training plan. Defines the report structure and how to turn `chess_analyst stats` output into conclusions. Triggers on "reporte de juego", "informe", "estilo de juego", "puntos de mejora", "plan de entrenamiento".
---

# Reporte de forma de juego

Entrada: el JSON de `python -m chess_analyst stats` (agregado) y, para ilustrar, los digests de las partidas (`show`). Salida: un Markdown en `reports/` con nombre `reporte_<YYYY-MM-DD>.md` (si ya existe, añade sufijo `_2`, `_3`...). Siempre en español.

## Reglas de análisis

- **Todo número del reporte debe provenir de `stats` o de un `show`**. No inventes porcentajes.
- Compara **tasas** (`severe_errors_per_100_moves`), no conteos absolutos, al contrastar fases, colores, piezas o estados de la posición.
- Declara el tamaño de muestra al inicio. Con menos de ~5 partidas, marca las conclusiones como "indicios"; con una sola partida, no hables de "estilo", solo de lo observado.
- Una debilidad es relevante si es **frecuente** (aparece en varias partidas) o **costosa** (aparece en los `critical_moments`). Prioriza máximo 3 puntos de mejora.
- Una fortaleza se sostiene con datos: precisión alta en una fase, buen rendimiento con un color, apertura con buen puntaje, partidas salvadas (`saved_games`).

## Cómo interpretar `stats`

| Campo | Lectura |
|---|---|
| `by_phase` | ¿En qué fase se concentran los errores graves por 100 jugadas? |
| `by_color` | Diferencias de precisión y resultado entre blancas y negras. |
| `by_piece_moved` | Piezas con las que se cometen más errores (p. ej. dama o caballo). |
| `by_position_state` | `advantage` con tasa alta de errores = problema de conversión; `disadvantage` con tasa alta = se hunde bajo presión; `equal` = precisión en posiciones neutras. |
| `tactical_flags` | `allowed_mate`, `loses_material`, `missed_mate`: descuidos tácticos. |
| `time_management` | Tasa de errores con poco reloj vs. reloj normal (solo si hay datos de reloj). |
| `openings` | Qué aperturas rinden y cuáles fallan en la propia fase de apertura. |
| `blown_wins` / `saved_games` | Partidas ventajosas desperdiciadas vs. posiciones perdidas rescatadas. |
| `games` | Serie cronológica: ¿mejora, empeora o es estable? |

## Estructura del reporte

```markdown
# Reporte de juego — fjcorreaa
Fecha · partidas analizadas · motor (Stockfish X, profundidad N) · periodo

## Resumen ejecutivo
3–5 viñetas: nivel observado, mayor fortaleza, mayor debilidad, prioridad de entrenamiento.

## Panorama general
Tabla: partidas, récord, puntaje %, precisión media, ACPL, errores graves por 100 jugadas. Por color.

## Estilo de juego
Descripción basada en datos (qué fases domina, cómo reacciona ante ventaja/desventaja, tipo de errores).

## Lo rescatable (fortalezas)
Con evidencia: números y jugadas/partidas concretas.

## Puntos de mejora
Máximo 3, ordenados por impacto. Cada uno: síntoma (dato), causa probable, ejemplo (partida + jugada + FEN), principio.

## Aperturas
Tabla de `openings` y recomendaciones.

## Momentos críticos recurrentes
Los `critical_moments` más instructivos, con la mejor alternativa y la idea.

## Plan de entrenamiento
Tareas concretas, medibles y con plazo (p. ej. próximas 2 semanas): tácticas, finales, repertorio, gestión del tiempo.

## Advertencias
Tamaño de muestra, partidas omitidas (`games_skipped_player_not_found`), PGN con errores, límites del análisis por profundidad.
```

Estilo: tablas para datos, prosa breve para interpretación, sin relleno. Termina siempre con el plan de entrenamiento y las advertencias.
