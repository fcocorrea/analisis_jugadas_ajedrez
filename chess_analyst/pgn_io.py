from __future__ import annotations

import glob
import hashlib
import re
from collections.abc import Iterable, Iterator
from pathlib import Path

import chess
import chess.pgn

_KEPT_HEADERS = (
    "Event",
    "Site",
    "Date",
    "UTCDate",
    "UTCTime",
    "Round",
    "White",
    "Black",
    "Result",
    "WhiteElo",
    "BlackElo",
    "TimeControl",
    "Termination",
    "Link",
)
_GLOB_CHARS = "*?["
_UNKNOWN = {"", "?", "-"}


def collect_pgn_files(inputs: Iterable[str]) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        if any(ch in raw for ch in _GLOB_CHARS):
            matches = [Path(m) for m in sorted(glob.glob(raw))]
            if not matches:
                raise FileNotFoundError(f"El patrón no coincide con ningún archivo: {raw}")
        else:
            matches = [Path(raw)]
        for path in matches:
            if path.is_dir():
                files.extend(sorted(path.rglob("*.pgn")))
            elif path.is_file():
                files.append(path)
            else:
                raise FileNotFoundError(f"No existe: {path}")
    return list(dict.fromkeys(files))


def iter_games(path: Path) -> Iterator[chess.pgn.Game]:
    with path.open(encoding="utf-8-sig", errors="replace") as handle:
        while (game := chess.pgn.read_game(handle)) is not None:
            if game.next() is not None:
                yield game


def player_color(game: chess.pgn.Game, player: str) -> chess.Color | None:
    target = player.casefold()
    white = game.headers.get("White", "").casefold()
    black = game.headers.get("Black", "").casefold()
    if white == target and black != target:
        return chess.WHITE
    if black == target and white != target:
        return chess.BLACK
    return None


def game_id(game: chess.pgn.Game) -> str:
    headers = game.headers
    moves = " ".join(move.uci() for move in game.mainline_moves())
    fingerprint = "|".join(
        [headers.get("White", ""), headers.get("Black", ""), headers.get("Date", ""),
         headers.get("UTCTime", ""), moves]
    )
    digest = hashlib.sha1(fingerprint.encode("utf-8")).hexdigest()[:8]
    date = headers.get("UTCDate") or headers.get("Date", "")
    date_part = "undated" if not date or "?" in date else date.replace(".", "-")
    players = f"{headers.get('White', '?')}_vs_{headers.get('Black', '?')}"
    slug = re.sub(r"[^A-Za-z0-9_-]", "_", players)
    return f"{date_part}_{slug}_{digest}"


def selected_headers(game: chess.pgn.Game) -> dict[str, str]:
    return {
        key: game.headers[key]
        for key in _KEPT_HEADERS
        if key in game.headers and game.headers[key] not in _UNKNOWN
    }


def opening_info(game: chess.pgn.Game) -> dict[str, str | None]:
    headers = game.headers
    eco = headers.get("ECO")
    name = headers.get("Opening")
    if not name or name in _UNKNOWN:
        slug = headers.get("ECOUrl", "").rstrip("/").rsplit("/", 1)[-1]
        name = re.split(r"-\d", slug)[0].replace("-", " ") or None
    return {"eco": None if eco in _UNKNOWN else eco, "name": name}
