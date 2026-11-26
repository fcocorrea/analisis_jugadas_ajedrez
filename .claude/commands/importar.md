---
description: Agrega un PGN nuevo al proyecto comparándolo antes con lo existente para no duplicar partidas
argument-hint: <archivo.pgn>
allowed-tools: Bash(python -m chess_analyst import:*), Bash(python -m chess_analyst analyze:*), Read, Glob
---

Incorpora un PGN nuevo sin duplicar partidas.

Entrada del usuario: `$ARGUMENTS` (ruta del PGN; si está vacío, busca con Glob los `.pgn` de `pgn/` y pregunta cuál es el nuevo).

## Flujo

1. Ejecuta `python -m chess_analyst import $ARGUMENTS --dry-run` y muestra al usuario el resultado: cuántas partidas son **nuevas** y cuántas **duplicadas**, con dónde están ya (`pgn/<archivo>` o `análisis …`).
2. Según el caso:
   - **Archivo fuera de `pgn/`:** ejecuta `python -m chess_analyst import $ARGUMENTS` (copia a `pgn/` solo las nuevas).
   - **Archivo ya dentro de `pgn/`:** informa las duplicadas. No modifiques el archivo salvo que el usuario lo pida; en ese caso, ejecuta con `--remove-duplicates`.
   - **Todas duplicadas:** dilo y no hagas nada más.
3. Si quedaron partidas nuevas, pregunta si quiere analizarlas con `/analizar` (no lo ejecutes sin que lo pida).

Responde en español, con cifras exactas de la salida del comando.
