---
description: Genera el reporte PDF de forma de juego (gráficos, estilo, fortalezas, puntos de mejora, plan) a partir de las partidas analizadas
argument-hint: [archivo.pgn | carpeta | patrón]  (por defecto: todas las partidas)
allowed-tools: Agent, Bash(python -m chess_analyst:*), Read, Write, Glob
---

Genera el reporte PDF de la forma de juego de `fjcorreaa`.

Entradas del usuario: `$ARGUMENTS` (vacío = todas las partidas de `pgn/`).

## Flujo

1. **Asegura los análisis.** Lanza el agente `pgn-analyzer` con las entradas (`$ARGUMENTS` o `pgn/`). Las partidas ya analizadas se reutilizan desde caché. Si alguna entrada es un PGN nuevo, el agente aplica antes la comparación contra lo existente (comando `import`), así que no se duplican partidas. Obtén de su respuesta la lista de JSON.
2. **Narrativa.** Lanza el agente `chess-report-writer` indicándole exactamente qué JSON incluir (todos si no se acotó). Te devolverá un resumen y la narrativa en un bloque ```json.
3. **Guarda y genera.** Obtén la fecha de hoy (`python -c "import datetime; print(datetime.date.today())"`), guarda el JSON tal cual en `reports/reporte_<fecha>.narrative.json` (si ya existe uno de hoy, usa sufijo `_2`) y ejecuta:
   `python -m chess_analyst report-pdf --narrative reports/reporte_<fecha>.narrative.json`
   - Si el comando falla por validación o por un ejemplo que no se resuelve, devuélvele el error exacto al agente (`SendMessage`) para que corrija, y repite.
   - Si imprime `ERROR de maquetación` (una página se pasa por X px), pide al agente que acorte los textos de esa sección y repite. El PDF se escribe de todos modos, pero no lo entregues hasta que no haya errores.
4. **Entrega.** Muestra al usuario la ruta del PDF y el resumen ejecutivo (fortaleza principal, debilidad principal, prioridad de entrenamiento). Menciona cuántas partidas sustentan las conclusiones y las advertencias relevantes.

## Reglas

- Responde en español.
- Si hay menos de 5 partidas, recuérdale al usuario que las conclusiones de estilo son indicios y que más PGN en `pgn/` mejoran el reporte.
- Si el análisis no produjo ninguna partida con `fjcorreaa`, detente y explica por qué (nombre de usuario en los headers) en lugar de generar un reporte vacío.
- Si falta Chrome/Edge para el PDF, dilo (el error lo indica) y sugiere `/chess-setup`; no inventes otro formato.
- No inventes cifras al resumir: todo viene del agente o de los datos.
