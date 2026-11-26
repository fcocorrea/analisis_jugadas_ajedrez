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
pgn/*.pgn ──analyze──▶ analysis/<game_id>.json ──show──▶ digest ──▶ chess-coach ──▶ reports/partidas/<id>.md
                                   └──stats──▶ stats.json ──▶ chess-report-writer ──▶ reports/reporte_<fecha>.md
```

El usuario deja sus partidas en `pgn/`. `examples/` contiene dos partidas de muestra que **no** se analizan por defecto (pásalas explícitamente si se quiere probar el entorno).

## Comandos (slash)

| Comando | Qué hace |
|---|---|
| `/chess-setup` | Verifica/instala Stockfish y dependencias; corre las pruebas. |
| `/analizar [pgn…]` | Analiza PGN(s) y entrega feedback de entrenador por partida. |
| `/partida <pgn\|game_id>` | Revisión profunda de una sola partida. |
| `/reporte [pgn…]` | Reporte de forma de juego: estilo, fortalezas, mejoras, plan. |

## Agentes (`.claude/agents/`)

| Agente | Rol |
|---|---|
| `pgn-analyzer` | Ejecuta el motor y verifica el resultado. No da consejos. |
| `chess-coach` | Profesor: explica errores, mejoras y lo rescatable de cada partida; verifica con `probe`. |
| `chess-report-writer` | Redacta el reporte agregado a partir de `stats`. |

## Skills (`.claude/skills/`)

- `chess-analysis`: uso del CLI, esquema del JSON, cómo interpretar evaluaciones y clasificaciones.
- `chess-coaching`: método pedagógico y taxonomía de errores.
- `chess-report`: estructura y criterios del reporte.

## Estructura

```
chess_analyst/   paquete Python (analyzer, engine, scoring, stats, digest, cli…)
tests/           pytest (integración con Stockfish se omite si no está instalado)
scripts/         install_stockfish.ps1
config.json      jugador, motor (profundidad, hilos, hash), umbrales, reloj
pgn/ analysis/ reports/   entrada, salida del motor, informes
```

## Motor

Stockfish se instala en `%LOCALAPPDATA%\chess_analyst\engines` (fuera de OneDrive, para no sincronizar ~100 MB). Orden de búsqueda: variable `STOCKFISH_PATH` → `engine.path` en `config.json` → carpeta de instalación → `engines/` → `PATH`.

## Desarrollo

- `python -m pytest -q` debe pasar antes de dar por terminado un cambio.
- Cambiar `config.json` (profundidad, jugador o umbrales) invalida el caché de análisis automáticamente.
- Si se modifica el esquema del JSON, sube `SCHEMA_VERSION` en `chess_analyst/analyzer.py` y actualiza `.claude/skills/chess-analysis/references/json-schema.md`.
