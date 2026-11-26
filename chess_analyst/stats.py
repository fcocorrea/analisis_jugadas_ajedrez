from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from .scoring import ERROR_CLASSES, PHASES, SEVERE_ERROR_CLASSES

ADVANTAGE_FROM = 65.0
DISADVANTAGE_UNTIL = 35.0
BLOWN_WIN_FROM = 80.0
SAVED_LOSS_UNTIL = 20.0
UNKNOWN_OPENING = "(sin dato)"

_OUTCOME_KEYS = {"win": "wins", "draw": "draws", "loss": "losses"}


def collect_analysis_files(inputs: Iterable[str]) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.glob("*.json")))
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(f"No existe: {path}")
    return list(dict.fromkeys(files))


def load_analyses(paths: Iterable[Path]) -> list[dict[str, Any]]:
    analyses = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "schema_version" in data and "moves" in data:
            analyses.append(data)
    return analyses


def _mean(values: Sequence[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def _per_100(count: int, total: int) -> float | None:
    return round(100 * count / total, 1) if total else None


def _player_moves(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    color = analysis["player"]["color"]
    return [m for m in analysis["moves"] if m["color"] == color]


def _error_summary(moves: Sequence[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter(m["classification"] for m in moves)
    severe = sum(counts[name] for name in SEVERE_ERROR_CLASSES)
    return {
        "moves": len(moves),
        "accuracy": _mean([m["accuracy"] for m in moves]),
        "inaccuracies": counts["inaccuracy"],
        "mistakes": counts["mistake"],
        "blunders": counts["blunder"],
        "severe_errors_per_100_moves": _per_100(severe, len(moves)),
    }


def _empty_record() -> dict[str, int]:
    return {"wins": 0, "draws": 0, "losses": 0, "unknown": 0}


def _tally(record: dict[str, int], outcome: str | None) -> None:
    record[_OUTCOME_KEYS.get(outcome or "", "unknown")] += 1


def _score_percent(record: dict[str, int]) -> float | None:
    decided = record["wins"] + record["draws"] + record["losses"]
    return round(100 * (record["wins"] + 0.5 * record["draws"]) / decided, 1) if decided else None


def _sort_key(analysis: dict[str, Any]) -> tuple[str, str]:
    headers = analysis["headers"]
    return (headers.get("UTCDate") or headers.get("Date", ""), headers.get("UTCTime", ""))


def _opening_family(analysis: dict[str, Any]) -> str:
    name = analysis["opening"].get("name")
    if not name:
        return analysis["opening"].get("eco") or UNKNOWN_OPENING
    return name.split(":")[0].strip()


def _position_state(win_before: float) -> str:
    if win_before >= ADVANTAGE_FROM:
        return "advantage"
    if win_before <= DISADVANTAGE_UNTIL:
        return "disadvantage"
    return "equal"


def _opponent_header(analysis: dict[str, Any], suffix: str) -> str | None:
    opponent = "Black" if analysis["player"]["color"] == "white" else "White"
    return analysis["headers"].get(f"{opponent}{suffix}")


def _game_row(analysis: dict[str, Any]) -> dict[str, Any]:
    color = analysis["player"]["color"]
    side = analysis["summary"][color]
    return {
        "game_id": analysis["game_id"],
        "date": analysis["headers"].get("UTCDate") or analysis["headers"].get("Date"),
        "color": color,
        "opponent": _opponent_header(analysis, ""),
        "opponent_elo": _opponent_header(analysis, "Elo"),
        "result": analysis["player"]["result"],
        "opening": _opening_family(analysis),
        "accuracy": side["accuracy"],
        "acpl": side["acpl"],
        "inaccuracies": side["counts"]["inaccuracy"],
        "mistakes": side["counts"]["mistake"],
        "blunders": side["counts"]["blunder"],
    }


def _critical_moment(game_id: str, move: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "ply", "move_number", "color", "san", "best_san", "win_loss", "eval_before",
        "eval_after", "phase", "piece", "flags", "fen_before",
    )
    return {"game_id": game_id, **{key: move.get(key) for key in keys}}


def _time_summary(moves: Sequence[dict[str, Any]], low_clock_seconds: float) -> dict[str, Any]:
    timed = [m for m in moves if m["clock_seconds"] is not None]
    low = [m for m in timed if m["clock_seconds"] < low_clock_seconds]
    normal = [m for m in timed if m["clock_seconds"] >= low_clock_seconds]

    def severe(subset: Sequence[dict[str, Any]]) -> int:
        return sum(1 for m in subset if m["classification"] in SEVERE_ERROR_CLASSES)

    return {
        "low_clock_threshold_seconds": low_clock_seconds,
        "moves_with_clock": len(timed),
        "severe_errors_per_100_moves_low_clock": _per_100(severe(low), len(low)),
        "severe_errors_per_100_moves_normal_clock": _per_100(severe(normal), len(normal)),
        "moves_low_clock": len(low),
    }


def aggregate(
    analyses: Sequence[dict[str, Any]], top_n: int = 10, low_clock_seconds: float = 60.0
) -> dict[str, Any]:
    games = sorted((a for a in analyses if a["player"]["color"]), key=_sort_key)
    skipped = [a["game_id"] for a in analyses if not a["player"]["color"]]

    all_moves: list[dict[str, Any]] = []
    moves_by_game: dict[str, list[dict[str, Any]]] = {}
    for analysis in games:
        moves = _player_moves(analysis)
        moves_by_game[analysis["game_id"]] = moves
        all_moves.extend(moves)

    overall_record = _empty_record()
    by_color: dict[str, dict[str, Any]] = {}
    for color in ("white", "black"):
        subset = [a for a in games if a["player"]["color"] == color]
        record = _empty_record()
        for analysis in subset:
            _tally(record, analysis["player"]["result"])
        by_color[color] = {
            "games": len(subset),
            "record": record,
            "score_percent": _score_percent(record),
            **_error_summary([m for a in subset for m in moves_by_game[a["game_id"]]]),
        }
    for analysis in games:
        _tally(overall_record, analysis["player"]["result"])

    openings: dict[str, dict[str, Any]] = {}
    for analysis in games:
        family = _opening_family(analysis)
        entry = openings.setdefault(family, {"games": 0, "record": _empty_record(), "moves": []})
        entry["games"] += 1
        _tally(entry["record"], analysis["player"]["result"])
        entry["moves"].extend(moves_by_game[analysis["game_id"]])
    opening_rows = [
        {
            "opening": family,
            "games": entry["games"],
            "record": entry["record"],
            "score_percent": _score_percent(entry["record"]),
            "accuracy": _mean([m["accuracy"] for m in entry["moves"]]),
            "opening_phase": _error_summary([m for m in entry["moves"] if m["phase"] == "opening"]),
        }
        for family, entry in openings.items()
    ]
    opening_rows.sort(key=lambda row: row["games"], reverse=True)

    blown_wins, saved_games = [], []
    for analysis in games:
        trajectory = analysis["summary"]["player_trajectory"]
        outcome = analysis["player"]["result"]
        if trajectory["max_win_percent"] >= BLOWN_WIN_FROM and outcome != "win":
            blown_wins.append(
                {"game_id": analysis["game_id"], "max_win_percent": trajectory["max_win_percent"], "result": outcome}
            )
        if trajectory["min_win_percent"] <= SAVED_LOSS_UNTIL and outcome != "loss":
            saved_games.append(
                {"game_id": analysis["game_id"], "min_win_percent": trajectory["min_win_percent"], "result": outcome}
            )

    severe_moves = [
        (analysis["game_id"], m)
        for analysis in games
        for m in moves_by_game[analysis["game_id"]]
        if m["classification"] in SEVERE_ERROR_CLASSES
    ]
    severe_moves.sort(key=lambda item: item[1]["win_loss"], reverse=True)

    pieces = sorted({m["piece"] for m in all_moves if m["piece"]})

    return {
        "player": games[0]["player"]["name"] if games else None,
        "games_analyzed": len(games),
        "games_skipped_player_not_found": skipped,
        "record": overall_record,
        "score_percent": _score_percent(overall_record),
        "overall": _error_summary(all_moves),
        "by_color": by_color,
        "by_phase": {
            phase: _error_summary([m for m in all_moves if m["phase"] == phase])
            for phase in PHASES
        },
        "by_piece_moved": {
            piece: _error_summary([m for m in all_moves if m["piece"] == piece]) for piece in pieces
        },
        "by_position_state": {
            state: _error_summary([m for m in all_moves if _position_state(m["win_before"]) == state])
            for state in ("advantage", "equal", "disadvantage")
        },
        "tactical_flags": dict(Counter(flag for m in all_moves for flag in m["flags"])),
        "time_management": _time_summary(all_moves, low_clock_seconds),
        "openings": opening_rows,
        "blown_wins": blown_wins,
        "saved_games": saved_games,
        "games": [_game_row(a) for a in games],
        "critical_moments": [_critical_moment(gid, m) for gid, m in severe_moves[:top_n]],
        "error_classes": list(ERROR_CLASSES),
    }
