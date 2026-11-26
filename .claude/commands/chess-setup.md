---
description: Verifica el entorno de análisis (Stockfish, python-chess, config) e instala lo que falte
allowed-tools: Bash(python -m chess_analyst doctor:*), Bash(python -m pip install:*), Bash(powershell -ExecutionPolicy Bypass -File scripts/install_stockfish.ps1:*), Bash(python -m pytest:*), Read
---

Verifica que el entorno de `chess_analyst` está operativo, desde la raíz del proyecto.

1. Ejecuta `python -m chess_analyst doctor`.
2. Si falla por `ModuleNotFoundError: chess`, ejecuta `python -m pip install -r requirements.txt` y repite el paso 1.
3. Si falla porque no se encuentra Stockfish, ejecuta `powershell -ExecutionPolicy Bypass -File scripts/install_stockfish.ps1` y repite el paso 1.
4. Si `doctor` pasa, ejecuta `python -m pytest -q` y reporta el resultado.
5. Lee `config.json` y confirma al usuario el jugador configurado (debe ser `fjcorreaa`), la profundidad del motor y los hilos.

Responde en español con un estado por componente (Stockfish, python-chess, configuración, pruebas) y, si algo falló, el error exacto y la acción recomendada.
