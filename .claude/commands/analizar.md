---
description: Analiza uno o varios PGN con Stockfish y entrega feedback de entrenador por partida
argument-hint: [archivo.pgn | carpeta | patrón] [--depth N] [--force]
allowed-tools: Agent, Bash(python -m chess_analyst:*), Read, Glob
---

Analiza partidas de ajedrez y entrega feedback de entrenador al alumno `fjcorreaa`.

Entradas del usuario: `$ARGUMENTS` (si está vacío, usa la carpeta `pgn/`).

## Flujo

1. **Análisis con el motor.** Lanza el agente `pgn-analyzer` con un prompt completo que incluya: las entradas (`$ARGUMENTS` o `pgn/`), las opciones que pidió el usuario (`--depth`, `--movetime`, `--force`), la instrucción de **comparar primero cualquier PGN nuevo contra lo existente** (comando `import`, para no duplicar partidas) y de devolver cuántas eran nuevas y duplicadas, además de la lista de rutas `analysis/<id>.json` con avisos. Espera su resultado.
2. **Revisión de cada partida.** Para cada JSON devuelto (omite los que tengan error de análisis), lanza el agente `chess-coach` indicando la ruta del JSON. Si son varias partidas (más de una), lánzalos **en paralelo en un solo mensaje**.
3. **Síntesis.** Presenta al usuario, por partida: resultado, precisión propia, y la revisión del entrenador (o un resumen con la ruta `reports/partidas/<id>.md` si es muy larga). Cierra con 2–3 líneas de patrones comunes si hubo más de una partida, y sugiere `/reporte` para el informe global.

## Reglas

- Responde en español.
- Verifica el resultado de los agentes: cada partida analizada debe tener su revisión, y toda evaluación citada debe provenir del motor. Si un agente falló, reporta cuál y por qué en lugar de rellenar con suposiciones.
- Si algún PGN no contiene a `fjcorreaa`, indícalo y pregunta de qué lado revisar.
