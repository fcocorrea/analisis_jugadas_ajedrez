import chess
import pytest

from chess_analyst.config import Thresholds
from chess_analyst.scoring import (
    BEST,
    BLUNDER,
    EXCELLENT,
    GOOD,
    INACCURACY,
    MISTAKE,
    classify_move,
    format_eval,
    game_phase,
    move_accuracy,
    win_percent,
)

THRESHOLDS = Thresholds()


def test_win_percent_is_symmetric_and_centered():
    assert win_percent(0) == pytest.approx(50)
    assert win_percent(300) + win_percent(-300) == pytest.approx(100)
    assert win_percent(10_000) > 99.9


@pytest.mark.parametrize(
    ("win_loss", "expected"),
    [
        (0.0, BEST),
        (1.9, EXCELLENT),
        (4.9, GOOD),
        (5.0, INACCURACY),
        (9.9, INACCURACY),
        (10.0, MISTAKE),
        (14.9, MISTAKE),
        (15.0, BLUNDER),
        (80.0, BLUNDER),
    ],
)
def test_classify_move_boundaries(win_loss, expected):
    assert classify_move(win_loss, False, THRESHOLDS) == expected


def test_engine_move_is_always_best():
    assert classify_move(30.0, True, THRESHOLDS) == BEST


def test_move_accuracy_is_bounded_and_decreasing():
    assert move_accuracy(0) == pytest.approx(100, abs=0.01)
    assert move_accuracy(5) > move_accuracy(20) > move_accuracy(60) >= 0


@pytest.mark.parametrize(
    ("cp", "mate", "expected"),
    [(35, None, "+0.35"), (-210, None, "-2.10"), (9_997, 3, "#3"), (-9_998, -2, "#-2"), (10_000, 0, "#")],
)
def test_format_eval(cp, mate, expected):
    assert format_eval(cp, mate) == expected


def test_game_phase_transitions():
    assert game_phase(chess.Board()) == "opening"
    middlegame = chess.Board("r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P4/2N1PN2/PPQ1BPPP/R1B2RK1 w - - 0 13")
    assert game_phase(middlegame) == "middlegame"
    rook_ending = chess.Board("8/5pk1/6p1/8/8/6P1/5PK1/3R4 w - - 0 40")
    assert game_phase(rook_ending) == "endgame"
