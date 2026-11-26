from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import chess.engine

from .config import PROJECT_ROOT, EngineConfig

ENV_VAR = "STOCKFISH_PATH"


class EngineNotFoundError(RuntimeError):
    pass


def install_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "chess_analyst" / "engines"


def _binaries_in(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    found = (
        p
        for p in directory.glob("stockfish*")
        if p.is_file() and p.suffix.lower() in ("", ".exe")
    )
    return sorted(found, reverse=True)


def find_stockfish(configured: str | None = None) -> Path:
    for source, value in ((ENV_VAR, os.environ.get(ENV_VAR)), ("config.json", configured)):
        if value:
            explicit = Path(value)
            if not explicit.is_file():
                raise EngineNotFoundError(f"{source} apunta a un archivo inexistente: {explicit}")
            return explicit

    candidates = [
        *_binaries_in(install_dir()),
        *_binaries_in(PROJECT_ROOT / "engines"),
    ]
    on_path = shutil.which("stockfish")
    if on_path:
        candidates.append(Path(on_path))

    if candidates:
        return candidates[0]

    raise EngineNotFoundError(
        "No se encontró Stockfish. Ejecuta scripts/install_stockfish.ps1, "
        f"define {ENV_VAR} o configura engine.path en config.json."
    )


def open_engine(cfg: EngineConfig) -> chess.engine.SimpleEngine:
    binary = find_stockfish(cfg.path)
    engine = chess.engine.SimpleEngine.popen_uci(str(binary))
    threads = max(1, min(cfg.threads, os.cpu_count() or 1))
    engine.configure({"Threads": threads, "Hash": cfg.hash_mb})
    return engine


def build_limit(cfg: EngineConfig) -> chess.engine.Limit:
    if cfg.depth is None and cfg.movetime is None:
        raise ValueError("engine.depth o engine.movetime deben estar definidos")
    return chess.engine.Limit(depth=cfg.depth, time=cfg.movetime)
