# chess_analyst — entorno de análisis de partidas de ajedrez

Entorno para analizar PGN con Stockfish y entrenar a **fjcorreaa** (el usuario; así aparece en los headers `White`/`Black`). Todas las respuestas, revisiones y reportes van **en español**.

## Reglas del proyecto

- Ejecuta todo desde esta carpeta (raíz del proyecto): `python -m chess_analyst <comando>`.
- **Los números vienen del motor.** Nunca cites evaluaciones, líneas o porcentajes que no estén en un JSON de `analysis/`, en la salida de `show`/`stats` o en una consulta `probe`.
- El alumno es siempre `fjcorreaa` (`config.json` → `player`). Si no aparece en los headers de un PGN, avisa y pregunta de qué lado analizar; no lo supongas.
- No modifiques los PGN del usuario ni los JSON de `analysis/` a mano. Para reanalizar usa `--force`.
- Prefiere extender `chess_analyst/` (con pruebas en `tests/`) antes que scripts sueltos.

## Flujo de trabajo

```
PGN nuevo ──import (compara con lo existente)──▶ pgn/*.pgn ──analyze──▶ analysis/<game_id>.json
analysis/ ──show──▶ digest ──▶ chess-coach ──▶ reports/partidas/<id>.md
analysis/ ──stats──▶ chess-report-writer ──▶ narrativa (JSON) ──report-pdf──▶ reports/reporte_<fecha>.pdf
```

El usuario deja sus partidas en `pgn/`. `examples/` contiene dos partidas de muestra que **no** se analizan por defecto (pásalas explícitamente si se quiere probar el entorno).

**Regla: PGN nuevo = comparar primero.** Cuando llegue un PGN nuevo (ruta dada o archivo recién copiado a `pgn/`), antes de analizarlo ejecuta `python -m chess_analyst import <archivo> --dry-run` para compararlo con las partidas ya existentes (otros PGN y análisis hechos) y no duplicar. Las partidas se identifican por `game_id` (fecha + jugadores + jugadas). Informa al usuario cuántas son nuevas y cuántas duplicadas.

## Comandos (slash)

| Comando | Qué hace |
|---|---|
| `/chess-setup` | Verifica/instala Stockfish y dependencias; corre las pruebas. |
| `/analizar [pgn…]` | Analiza PGN(s) y entrega feedback de entrenador por partida. |
| `/partida <pgn\|game_id>` | Revisión profunda de una sola partida. |
| `/importar <pgn>` | Agrega un PGN nuevo a `pgn/` comparándolo antes con lo existente (sin duplicar). |
| `/reporte [pgn…]` | Reporte PDF con gráficos: estilo, fortalezas, mejoras, plan. |

## Agentes (`.claude/agents/`)

| Agente | Rol |
|---|---|
| `pgn-analyzer` | Ejecuta el motor y verifica el resultado. No da consejos. |
| `chess-coach` | Profesor: explica errores, mejoras y lo rescatable de cada partida; verifica con `probe`. |
| `chess-report-writer` | Redacta la narrativa (JSON) del reporte a partir de `stats`; el PDF lo genera `report-pdf`. |

## Skills (`.claude/skills/`)

- `chess-analysis`: uso del CLI, esquema del JSON, cómo interpretar evaluaciones y clasificaciones.
- `chess-coaching`: método pedagógico y taxonomía de errores.
- `chess-report`: flujo del reporte PDF, esquema de la narrativa y criterios.

## Estructura

```
chess_analyst/   paquete Python (analyzer, engine, scoring, stats, digest, library, report_pdf/, cli…)
tests/           pytest (integración con Stockfish se omite si no está instalado)
scripts/         install_stockfish.ps1
config.json      jugador, motor (profundidad, hilos, hash), umbrales, reloj
pgn/ analysis/ reports/   entrada, salida del motor, informes
```

## Motor

Stockfish se instala en `%LOCALAPPDATA%\chess_analyst\engines` (fuera de OneDrive, para no sincronizar ~100 MB). Orden de búsqueda: variable `STOCKFISH_PATH` → `engine.path` en `config.json` → carpeta de instalación → `engines/` → `PATH`.

## Reporte PDF

`python -m chess_analyst report-pdf --narrative reports/reporte_<fecha>.narrative.json` calcula los gráficos desde `analysis/` y toma el texto del entrenador de la narrativa (esquema en `.claude/skills/chess-report/references/narrative-schema.md`). Requiere Chrome o Edge (variable `CHROME_PATH` para una ruta propia). Un subagente devuelve la narrativa como texto; quien orquesta la guarda y genera el PDF. Si una página se desborda, el comando lo informa y devuelve código 1.

## Desarrollo

- `python -m pytest -q` debe pasar antes de dar por terminado un cambio.
- Cambiar `config.json` (profundidad, jugador o umbrales) invalida el caché de análisis automáticamente.
- Si se modifica el esquema del JSON, sube `SCHEMA_VERSION` en `chess_analyst/analyzer.py` y actualiza `.claude/skills/chess-analysis/references/json-schema.md`.
