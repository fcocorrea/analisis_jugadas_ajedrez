from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chess
import chess.engine
import chess.pgn

from .config import Config
from .pgn_io import game_id, opening_info, player_color, selected_headers
from .scoring import (
    ACPL_CAP_CP,
    BEST,
    CLASSIFICATIONS,
    ERROR_CLASSES,
    EXCELLENT,
    MATE_SCORE,
    PHASES,
    SEVERE_ERROR_CLASSES,
    classify_move,
    format_eval,
    game_phase,
    move_accuracy,
    win_percent,
)

SCHEMA_VERSION = 1
BEST_LINE_LENGTH = 5
PUNISHING_LINE_LENGTH = 4
MIN_PIECE_VALUE_LOST = chess.KNIGHT

_RESULT_OUTCOMES = {
    "1-0": {chess.WHITE: "win", chess.BLACK: "loss"},
    "0-1": {chess.WHITE: "loss", chess.BLACK: "win"},
    "1/2-1/2": {chess.WHITE: "draw", chess.BLACK: "draw"},
}


@dataclass(frozen=True)
class Evaluation:
    """Engine verdict on a position. `cp` and `mate` are from White's point of view."""

    cp: int
    mate: int | None
    pv: tuple[chess.Move, ...]

    @property
    def best_move(self) -> chess.Move | None:
        return self.pv[0] if self.pv else None


def evaluate(
    engine: chess.engine.SimpleEngine,
    board: chess.Board,
    limit: chess.engine.Limit,
    token: object,
) -> Evaluation:
    if board.is_checkmate():
        cp = -MATE_SCORE if board.turn == chess.WHITE else MATE_SCORE
        return Evaluation(cp=cp, mate=0, pv=())
    if board.is_game_over():
        return Evaluation(cp=0, mate=None, pv=())
    info = engine.analyse(board, limit, game=token)
    score = info["score"].white()
    return Evaluation(
        cp=score.score(mate_score=MATE_SCORE),
        mate=score.mate(),
        pv=tuple(info.get("pv", ())),
    )


def _color_name(color: chess.Color) -> str:
    return "white" if color == chess.WHITE else "black"


def _sign(color: chess.Color) -> int:
    return 1 if color == chess.WHITE else -1


def _mover_win_percent(cp: int, color: chess.Color) -> float:
    white_win = win_percent(cp)
    return white_win if color == chess.WHITE else 100 - white_win


def san_line(board: chess.Board, moves: Sequence[chess.Move], length: int) -> list[str]:
    scratch = board.copy(stack=False)
    line: list[str] = []
    for move in moves[:length]:
        line.append(scratch.san(move))
        scratch.push(move)
    return line


def _captured_piece_name(board: chess.Board, move: chess.Move) -> str | None:
    if board.is_en_passant(move):
        return chess.piece_name(chess.PAWN)
    piece = board.piece_at(move.to_square)
    return chess.piece_name(piece.piece_type) if piece else None


def _mate_flags(
    sign: int, before: Evaluation, after: Evaluation, mate_delivered: bool
) -> list[str]:
    mover_mate_before = None if before.mate is None else before.mate * sign
    mover_mate_after = (
        None if after.mate is None or mate_delivered else after.mate * sign
    )
    flags: list[str] = []
    had_mate = mover_mate_before is not None and mover_mate_before > 0
    keeps_mate = mate_delivered or (mover_mate_after is not None and mover_mate_after > 0)
    if had_mate and not keeps_mate:
        flags.append("missed_mate")
    was_getting_mated = mover_mate_before is not None and mover_mate_before < 0
    if mover_mate_after is not None and mover_mate_after < 0 and not was_getting_mated:
        flags.append("allowed_mate")
    return flags


def _move_record(
    ply: int,
    board: chess.Board,
    node: chess.pgn.GameNode,
    before: Evaluation,
    after: Evaluation,
    cfg: Config,
) -> dict[str, Any]:
    move = node.move
    assert move is not None
    color = board.turn
    sign = _sign(color)
    best = before.best_move
    is_engine_move = move == best

    win_before = _mover_win_percent(before.cp, color)
    win_after = _mover_win_percent(after.cp, color)
    win_loss = 0.0 if is_engine_move else max(0.0, win_before - win_after)
    cp_loss = 0 if is_engine_move else max(0, sign * (before.cp - after.cp))
    classification = classify_move(win_loss, is_engine_move, cfg.thresholds)

    moved_piece = board.piece_at(move.from_square)
    record: dict[str, Any] = {
        "ply": ply,
        "move_number": board.fullmove_number,
        "color": _color_name(color),
        "san": board.san(move),
        "uci": move.uci(),
        "fen_before": board.fen(),
        "phase": game_phase(board),
        "piece": chess.piece_name(moved_piece.piece_type) if moved_piece else None,
        "is_capture": board.is_capture(move),
        "gives_check": board.gives_check(move),
        "eval_before": format_eval(before.cp, before.mate),
        "eval_after": format_eval(after.cp, after.mate),
        "cp_before": before.cp,
        "cp_after": after.cp,
        "win_before": round(win_before, 1),
        "win_after": round(win_after, 1),
        "win_loss": round(win_loss, 1),
        "cp_loss": cp_loss,
        "accuracy": round(move_accuracy(win_loss), 1),
        "classification": classification,
        "clock_seconds": node.clock(),
        "flags": [],
    }

    if best is not None and classification not in (BEST, EXCELLENT):
        record["best_san"] = board.san(best)
        record["best_uci"] = best.uci()
        record["best_line"] = san_line(board, before.pv, BEST_LINE_LENGTH)

    board_after = board.copy(stack=False)
    board_after.push(move)
    record["flags"].extend(_mate_flags(sign, before, after, board_after.is_checkmate()))

    if classification in ERROR_CLASSES and after.best_move is not None:
        record["punishing_line"] = san_line(board_after, after.pv, PUNISHING_LINE_LENGTH)
        captured = _captured_piece_name(board_after, after.best_move)
        record["refutation_captures"] = captured
        if (
            classification in SEVERE_ERROR_CLASSES
            and captured is not None
            and chess.PIECE_NAMES.index(captured) >= MIN_PIECE_VALUE_LOST
        ):
            record["flags"].append("loses_material")

    return record


def _mean(values: Sequence[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def _summarize_side(
    records: Sequence[dict[str, Any]], low_clock_seconds: float
) -> dict[str, Any] | None:
    if not records:
        return None

    counts = {name: 0 for name in CLASSIFICATIONS}
    for record in records:
        counts[record["classification"]] += 1

    phases: dict[str, dict[str, Any]] = {}
    for phase in PHASES:
        in_phase = [r for r in records if r["phase"] == phase]
        if not in_phase:
            continue
        phases[phase] = {
            "moves": len(in_phase),
            "accuracy": _mean([r["accuracy"] for r in in_phase]),
            **{
                name: sum(1 for r in in_phase if r["classification"] == name)
                for name in ERROR_CLASSES
            },
        }

    timed = [r for r in records if r["clock_seconds"] is not None]
    low_clock = [r for r in timed if r["clock_seconds"] < low_clock_seconds]

    return {
        "moves": len(records),
        "accuracy": _mean([r["accuracy"] for r in records]),
        "acpl": _mean([min(r["cp_loss"], ACPL_CAP_CP) for r in records]),
        "counts": counts,
        "phases": phases,
        "time": {
            "has_clock_data": bool(timed),
            "moves_below_threshold": len(low_clock),
            "errors_below_threshold": sum(
                1 for r in low_clock if r["classification"] in ERROR_CLASSES
            ),
        },
    }


def _player_trajectory(
    records: Sequence[dict[str, Any]], color: chess.Color
) -> dict[str, float] | None:
    if not records:
        return None
    color_name = _color_name(color)
    player_wins = [
        r["win_after"] if r["color"] == color_name else 100 - r["win_after"]
        for r in records
    ]
    return {"min_win_percent": round(min(player_wins), 1), "max_win_percent": round(max(player_wins), 1)}


def analyze_game(
    engine: chess.engine.SimpleEngine,
    game: chess.pgn.Game,
    cfg: Config,
    limit: chess.engine.Limit,
    source_file: Path,
) -> dict[str, Any]:
    identifier = game_id(game)
    nodes = list(game.mainline())

    board = game.board()
    evaluations = [evaluate(engine, board, limit, identifier)]
    for node in nodes:
        board.push(node.move)
        evaluations.append(evaluate(engine, board, limit, identifier))

    board = game.board()
    records: list[dict[str, Any]] = []
    for index, node in enumerate(nodes):
        records.append(
            _move_record(index + 1, board, node, evaluations[index], evaluations[index + 1], cfg)
        )
        board.push(node.move)

    color = player_color(game, cfg.player)
    result = game.headers.get("Result", "*")
    outcome = _RESULT_OUTCOMES.get(result, {}).get(color) if color is not None else None

    summary = {
        "white": _summarize_side([r for r in records if r["color"] == "white"], cfg.low_clock_seconds),
        "black": _summarize_side([r for r in records if r["color"] == "black"], cfg.low_clock_seconds),
        "player_trajectory": _player_trajectory(records, color) if color is not None else None,
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "game_id": identifier,
        "source_file": source_file.name,
        "headers": selected_headers(game),
        "opening": opening_info(game),
        "player": {
            "name": cfg.player,
            "color": _color_name(color) if color is not None else None,
            "result": outcome,
        },
        "result": result,
        "engine": {
            "name": engine.id.get("name", "Stockfish"),
            "depth": cfg.engine.depth,
            "movetime": cfg.engine.movetime,
        },
        "thresholds": {
            "excellent": cfg.thresholds.excellent,
            "inaccuracy": cfg.thresholds.inaccuracy,
            "mistake": cfg.thresholds.mistake,
            "blunder": cfg.thresholds.blunder,
        },
        "parse_errors": [str(error) for error in game.errors],
        "summary": summary,
        "moves": records,
    }
