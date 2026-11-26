from __future__ import annotations

import math

import chess

from .config import Thresholds

MATE_SCORE = 10_000
ACPL_CAP_CP = 1_000

BEST = "best"
EXCELLENT = "excellent"
GOOD = "good"
INACCURACY = "inaccuracy"
MISTAKE = "mistake"
BLUNDER = "blunder"

CLASSIFICATIONS = (BEST, EXCELLENT, GOOD, INACCURACY, MISTAKE, BLUNDER)
ERROR_CLASSES = (INACCURACY, MISTAKE, BLUNDER)
SEVERE_ERROR_CLASSES = (MISTAKE, BLUNDER)

OPENING = "opening"
MIDDLEGAME = "middlegame"
ENDGAME = "endgame"
PHASES = (OPENING, MIDDLEGAME, ENDGAME)

_PIECE_VALUES = {chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
_OPENING_MAX_FULLMOVE = 12
_OPENING_MIN_MATERIAL = 50
_ENDGAME_MAX_MATERIAL = 26


def win_percent(cp: float) -> float:
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def move_accuracy(win_loss: float) -> float:
    raw = 103.1668 * math.exp(-0.04354 * win_loss) - 3.1669
    return max(0.0, min(100.0, raw))


def classify_move(win_loss: float, is_engine_move: bool, thresholds: Thresholds) -> str:
    if is_engine_move or win_loss <= 0.0:
        return BEST
    if win_loss < thresholds.excellent:
        return EXCELLENT
    if win_loss < thresholds.inaccuracy:
        return GOOD
    if win_loss < thresholds.mistake:
        return INACCURACY
    if win_loss < thresholds.blunder:
        return MISTAKE
    return BLUNDER


def format_eval(cp: int, mate: int | None) -> str:
    if mate is None:
        return f"{cp / 100:+.2f}"
    if mate == 0:
        return "#"
    return f"#{mate}" if mate > 0 else f"#-{abs(mate)}"


def non_pawn_material(board: chess.Board) -> int:
    return sum(
        value * len(board.pieces(piece_type, color))
        for piece_type, value in _PIECE_VALUES.items()
        for color in (chess.WHITE, chess.BLACK)
    )


def game_phase(board: chess.Board) -> str:
    material = non_pawn_material(board)
    if material <= _ENDGAME_MAX_MATERIAL:
        return ENDGAME
    if board.fullmove_number <= _OPENING_MAX_FULLMOVE and material >= _OPENING_MIN_MATERIAL:
        return OPENING
    return MIDDLEGAME
