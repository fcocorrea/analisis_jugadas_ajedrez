---
name: chess-analysis
description: Use when you need to analyze chess games (PGN) with Stockfish, run the chess_analyst CLI (doctor, analyze, show, stats, probe), read the per-game analysis JSON, or interpret engine evaluations, accuracy, ACPL and move classifications (best, inaccuracy, mistake, blunder). Triggers on "analizar partida", "analizar PGN", "Stockfish", "evaluación", "precisión", "centipeones".
---

# Análisis de partidas con Stockfish

Todo el análisis numérico sale del CLI `chess_analyst`. Nunca estimes evaluaciones "de memoria": si un número o una variante no está en el JSON/digest, verifícalo con `probe`.

## Reglas de ejecución

- Ejecuta siempre desde la raíz del proyecto (`chess_analyst/`): `python -m chess_analyst <comando>`.
- El jugador objetivo es `fjcorreaa` (definido en `config.json`; el color se detecta por los headers `White`/`Black`, sin distinguir mayúsculas).
- **PGN nuevo = comparar primero.** Antes de agregar o analizar un PGN nuevo, ejecuta `import` (ver tabla) para no duplicar partidas. Una partida se identifica por su `game_id` (fecha + jugadores + jugadas), así que el mismo juego exportado dos veces se detecta aunque el archivo se llame distinto.
- Los resultados van a `analysis/<game_id>.json`; el caché evita reanalizar si no cambian profundidad, jugador ni umbrales.

## Comandos

| Comando | Para qué |
|---|---|
| `python -m chess_analyst doctor` | Verifica Stockfish, python-chess y config. Exit 1 si falta el motor. |
| `python -m chess_analyst import <pgn> [--dry-run] [--remove-duplicates]` | **Primer paso con cualquier PGN nuevo.** Compara sus partidas con las ya existentes (otros PGN de `pgn/` y análisis hechos) por `game_id` y solo copia a `pgn/` las nuevas. Imprime `NUEVA` / `DUPLICADA <id> (ya está en …)`. Con un archivo que ya está en `pgn/`, solo informa; `--remove-duplicates` reescribe ese archivo sin las repetidas. |
| `python -m chess_analyst analyze [pgn...] [--depth N] [--movetime S] [--force]` | Analiza archivos, carpetas o patrones (por defecto `pgn/`). Imprime `OK <ruta>` o `CACHE <ruta>` por partida. |
| `python -m chess_analyst show <json\|carpeta> [--side player\|opponent\|both] [--min-class inaccuracy\|mistake\|blunder]` | Digest legible: precisión, fases, momentos críticos con mejor jugada, castigo y FEN. |
| `python -m chess_analyst stats [json\|carpeta] [--top N] [--out archivo]` | JSON agregado del jugador (récord, fases, aperturas, reloj, patrones, momentos críticos). |
| `python -m chess_analyst report-pdf --narrative <json>` | Genera el reporte PDF (gráficos + narrativa). Ver skill `chess-report`. Requiere Chrome o Edge. |
| `python -m chess_analyst probe "<FEN>" [--moves "e4 e5"] [--multipv 3] [--depth N]` | Consulta de líneas candidatas en una posición concreta. |

Si `doctor` falla por falta de Stockfish: `powershell -File scripts/install_stockfish.ps1`.

Un PGN con jugadas ilegales se analiza hasta la última jugada válida y queda registrado en `parse_errors`: repórtalo al usuario.

## Cómo leer las métricas

- **Evaluación**: siempre desde el punto de vista de las blancas (`+0.50` ventaja blanca; `#3` mate blanco en 3; `#-2` mate negro en 2).
- **Probabilidad de ganar** (`win_before`, `win_after`): desde el punto de vista de quien mueve; usa la curva de Lichess sobre centipeones. La clasificación se basa en cuánto cae (`win_loss`, en puntos porcentuales):

  | Clase | `win_loss` |
  |---|---|
  | best | jugada del motor |
  | excellent | < 2 |
  | good | < 5 |
  | inaccuracy | 5 – 10 |
  | mistake | 10 – 15 |
  | blunder | ≥ 15 |

- **Precisión** (0–100) y **ACPL** (pérdida media en centipeones, tope 1000 por jugada) resumen la calidad por bando. Como referencia orientativa: precisión >90 muy buena, 75–90 correcta, <70 floja para un jugador de club.
- **Fases**: apertura (hasta la jugada 12 con material casi completo), final (poco material pesado) y medio juego.
- **Etiquetas** (`flags`): `missed_mate`, `allowed_mate`, `loses_material`.

## Matices que debes respetar

1. **Posiciones decididas**: un "error" cuando la partida ya estaba ganada/perdida (`win_before` <10 o >90) tiene poco valor didáctico. No lo trates como un fallo central.
2. **`missed_mate` con `win_loss` ≈ 0**: se perdió el mate pero la posición seguía ganada; menciónalo como eficiencia, no como desastre.
3. **Profundidad fija** (18 por defecto): en posiciones muy tácticas la evaluación puede cambiar con más profundidad. Ante dudas, `probe --depth 24`.
4. **Una sola partida es muestra pequeña**: para conclusiones de estilo se necesitan varias partidas; dilo explícitamente.

El esquema completo del JSON está en [references/json-schema.md](references/json-schema.md).
