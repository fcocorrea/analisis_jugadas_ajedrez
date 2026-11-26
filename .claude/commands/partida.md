---
description: Revisión profunda de una sola partida (analiza si hace falta y explica errores y mejoras)
argument-hint: <archivo.pgn | game_id> [--depth N]
allowed-tools: Agent, Bash(python -m chess_analyst:*), Read, Glob
---

Haz una revisión profunda de una partida para `fjcorreaa`.

Entrada del usuario: `$ARGUMENTS`

## Flujo

1. Determina qué partida es:
   - Si es un `.pgn`, será analizado en el paso 2. Si el archivo contiene varias partidas, avisa y pregunta cuál (o sugiere `/analizar`).
   - Si es un `game_id`, busca `analysis/<game_id>*.json` con Glob y salta al paso 3.
   - Si no hay argumento, lista los JSON de `analysis/` y pregunta cuál revisar.
2. Lanza el agente `pgn-analyzer` con la ruta y las opciones recibidas; obtén la ruta del JSON resultante.
3. Lanza el agente `chess-coach` con la ruta del JSON y pídele una revisión **profunda**: usa `--min-class inaccuracy`, `--side both` para entender la historia de la partida, y verifica con `probe` cada momento clave.
4. Presenta la revisión completa al usuario y la ruta `reports/partidas/<game_id>.md`.

Responde en español. No muestres evaluaciones o variantes que no vengan del motor.
