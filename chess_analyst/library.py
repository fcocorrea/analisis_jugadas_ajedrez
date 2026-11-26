from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import chess.pgn

from .pgn_io import game_id, iter_games


@dataclass
class ImportPlan:
    source: Path
    in_place: bool
    new_games: list[chess.pgn.Game] = field(default_factory=list)
    new_ids: list[str] = field(default_factory=list)
    duplicates: list[tuple[str, str]] = field(default_factory=list)


def known_game_ids(pgn_dir: Path, analysis_dir: Path, exclude: Path | None = None) -> dict[str, str]:
    known: dict[str, str] = {}
    if analysis_dir.is_dir():
        for path in sorted(analysis_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict) and "game_id" in data:
                known[data["game_id"]] = f"análisis {path.name}"
    if pgn_dir.is_dir():
        for path in sorted(pgn_dir.rglob("*.pgn")):
            if exclude is not None and path.resolve() == exclude.resolve():
                continue
            for game in iter_games(path):
                known[game_id(game)] = f"pgn/{path.relative_to(pgn_dir).as_posix()}"
    return known


def plan_import(source: Path, pgn_dir: Path, analysis_dir: Path) -> ImportPlan:
    in_place = pgn_dir.exists() and pgn_dir.resolve() in source.resolve().parents
    known = known_game_ids(pgn_dir, analysis_dir, exclude=source if in_place else None)
    plan = ImportPlan(source=source, in_place=in_place)
    seen_in_file: set[str] = set()
    for game in iter_games(source):
        identifier = game_id(game)
        if identifier in known:
            plan.duplicates.append((identifier, known[identifier]))
        elif identifier in seen_in_file:
            plan.duplicates.append((identifier, "el mismo archivo"))
        else:
            seen_in_file.add(identifier)
            plan.new_games.append(game)
            plan.new_ids.append(identifier)
    return plan


def _unique_path(directory: Path, stem: str) -> Path:
    candidate = directory / f"{stem}.pgn"
    counter = 2
    while candidate.exists():
        candidate = directory / f"{stem}_{counter}.pgn"
        counter += 1
    return candidate


def serialize(games: list[chess.pgn.Game]) -> str:
    return "\n\n".join(str(game) for game in games) + "\n"


def write_new_games(plan: ImportPlan, pgn_dir: Path) -> Path | None:
    if not plan.new_games:
        return None
    pgn_dir.mkdir(parents=True, exist_ok=True)
    target = _unique_path(pgn_dir, plan.source.stem)
    target.write_text(serialize(plan.new_games), encoding="utf-8")
    return target


def rewrite_without_duplicates(plan: ImportPlan) -> None:
    plan.source.write_text(serialize(plan.new_games), encoding="utf-8")
