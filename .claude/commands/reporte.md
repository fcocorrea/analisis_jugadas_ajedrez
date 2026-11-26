---
description: Genera el reporte de forma de juego (estilo, fortalezas, puntos de mejora, plan) a partir de las partidas analizadas
argument-hint: [archivo.pgn | carpeta | patrón]  (por defecto: todas las partidas)
allowed-tools: Agent, Bash(python -m chess_analyst:*), Read, Glob
---

Genera el reporte de la forma de juego de `fjcorreaa`.

Entradas del usuario: `$ARGUMENTS` (vacío = todas las partidas de `pgn/`).

## Flujo

1. **Asegura los análisis.** Lanza el agente `pgn-analyzer` con las entradas (`$ARGUMENTS` o `pgn/`). Las partidas ya analizadas se reutilizan desde caché, así que es barato repetirlo. Obtén de su respuesta la lista de JSON.
2. **Redacta el reporte.** Lanza el agente `chess-report-writer` indicándole exactamente qué JSON incluir (todos si no se acotó), y que guarde `reports/reporte_<fecha>.md`.
3. **Entrega.** Muestra al usuario la ruta del reporte y su resumen ejecutivo (fortaleza principal, debilidad principal, prioridad de entrenamiento). Menciona cuántas partidas sustentan las conclusiones y cualquier advertencia (muestra pequeña, partidas omitidas).

## Reglas

- Responde en español.
- Si hay menos de 5 partidas, recuérdale al usuario que las conclusiones de estilo son indicios y que más PGN en `pgn/` mejoran el reporte.
- Si el análisis no produjo ninguna partida con `fjcorreaa`, detente y explica por qué (nombre de usuario en los headers) en lugar de generar un reporte vacío.
