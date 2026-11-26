from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, TypeVar

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"
PGN_DIR = PROJECT_ROOT / "pgn"
ANALYSIS_DIR = PROJECT_ROOT / "analysis"
REPORTS_DIR = PROJECT_ROOT / "reports"

DEFAULT_PLAYER = "fjcorreaa"

T = TypeVar("T")


@dataclass(frozen=True)
class EngineConfig:
    path: str | None = None
    threads: int = 4
    hash_mb: int = 256
    depth: int | None = 18
    movetime: float | None = None


@dataclass(frozen=True)
class Thresholds:
    """Win-probability drop (percentage points) that triggers each class."""

    excellent: float = 2.0
    inaccuracy: float = 5.0
    mistake: float = 10.0
    blunder: float = 15.0


@dataclass(frozen=True)
class Config:
    player: str = DEFAULT_PLAYER
    engine: EngineConfig = field(default_factory=EngineConfig)
    thresholds: Thresholds = field(default_factory=Thresholds)
    low_clock_seconds: float = 60.0


def _build(cls: type[T], raw: dict[str, Any] | None, section: str) -> T:
    raw = raw or {}
    known = {f.name for f in fields(cls)}  # type: ignore[arg-type]
    unknown = sorted(set(raw) - known)
    if unknown:
        raise ValueError(
            f"config.json: claves desconocidas en '{section}': {', '.join(unknown)}"
        )
    return cls(**raw)


def load_config(path: Path = CONFIG_PATH) -> Config:
    if not path.exists():
        return Config()
    raw = json.loads(path.read_text(encoding="utf-8"))
    unknown = sorted(set(raw) - {"player", "engine", "thresholds", "low_clock_seconds"})
    if unknown:
        raise ValueError(f"config.json: claves desconocidas: {', '.join(unknown)}")
    return Config(
        player=raw.get("player", DEFAULT_PLAYER),
        engine=_build(EngineConfig, raw.get("engine"), "engine"),
        thresholds=_build(Thresholds, raw.get("thresholds"), "thresholds"),
        low_clock_seconds=float(raw.get("low_clock_seconds", 60.0)),
    )
