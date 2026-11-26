# chess_analyst

Entorno para analizar partidas de ajedrez con Stockfish y recibir feedback de entrenador, orquestado con Claude Code (agentes, skills y comandos) sobre un CLI en Python.

## Puesta en marcha

```powershell
python -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts/install_stockfish.ps1
python -m chess_analyst doctor
```

Esto instala `python-chess`, descarga Stockfish (release oficial) en `%LOCALAPPDATA%\chess_analyst\engines` y comprueba que todo responde. Desde Claude Code, `/chess-setup` hace lo mismo.

## Uso desde Claude Code

1. Copia tus PGN a `pgn/` (los headers deben llevar `fjcorreaa` como `White` o `Black`).
2. Usa los comandos:

| Comando | Resultado |
|---|---|
| `/analizar` | Análisis + revisión del entrenador de cada partida nueva. |
| `/partida <pgn>` | Revisión profunda de una partida. |
| `/importar <pgn>` | Agrega un PGN nuevo a `pgn/` comparándolo antes con lo existente: solo entran las partidas que no tenías. |
| `/reporte` | `reports/reporte_<fecha>.pdf`: reporte con gráficos, tableros de las jugadas clave, estilo de juego, fortalezas, puntos de mejora y plan de entrenamiento. |

Los agentes (`pgn-analyzer`, `chess-coach`, `chess-report-writer`) y las skills viven en `.claude/`. Si Claude Code ya estaba abierto al crearlos, reinícialo o ejecuta `/agents` para que los detecte.

Para probar sin tus partidas: `/analizar examples/ejemplo.pgn`.

## Uso directo del CLI

```powershell
python -m chess_analyst import nuevo.pgn                 # agrega solo las partidas que no tenías
python -m chess_analyst analyze pgn                      # todas las partidas de pgn/
python -m chess_analyst analyze mi.pgn --depth 22 --force
python -m chess_analyst show analysis --min-class mistake
python -m chess_analyst stats --out reports/stats.json
python -m chess_analyst probe "<FEN>" --multipv 3
python -m chess_analyst report-pdf --narrative reports/reporte_<fecha>.narrative.json   # PDF (requiere Chrome o Edge)
```

Cada partida genera `analysis/<game_id>.json` con la evaluación, clasificación (mejor, excelente, buena, imprecisión, error, error grave), precisión, ACPL, fase, etiquetas tácticas (`missed_mate`, `allowed_mate`, `loses_material`) y reloj si el PGN trae `[%clk]`. El esquema está en `.claude/skills/chess-analysis/references/json-schema.md`.

## Cómo se evalúa

- Evaluación de Stockfish convertida a probabilidad de ganar (curva de Lichess). Una jugada se clasifica por cuántos puntos porcentuales pierde: imprecisión ≥ 5, error ≥ 10, error grave ≥ 15 (configurable en `config.json`).
- La precisión por jugada usa la fórmula de Lichess; la de la partida es la media simple de sus jugadas (puede diferir ligeramente de la que muestra Lichess, que pondera por volatilidad).
- Con profundidad fija (18 por defecto) las posiciones muy tácticas pueden variar al profundizar: `probe --depth 24` permite contrastar.

## Configuración (`config.json`)

| Clave | Significado |
|---|---|
| `player` | Usuario del alumno (`fjcorreaa`). |
| `engine.depth` / `engine.movetime` | Profundidad fija o segundos por posición. |
| `engine.threads` / `engine.hash_mb` | Recursos del motor. |
| `engine.path` | Ruta explícita a Stockfish (opcional). |
| `thresholds` | Umbrales de clasificación en puntos porcentuales. |
| `low_clock_seconds` | Segundos restantes por debajo de los cuales se considera apuro de tiempo. |

## Pruebas

```powershell
python -m pytest -q
```
