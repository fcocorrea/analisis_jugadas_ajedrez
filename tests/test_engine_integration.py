import io

import chess.pgn
import pytest

from chess_analyst.analyzer import analyze_game
from chess_analyst.config import Config, EngineConfig
from chess_analyst.engine import EngineNotFoundError, build_limit, find_stockfish, open_engine
from chess_analyst.stats import aggregate

try:
    find_stockfish()
except EngineNotFoundError:
    pytest.skip("Stockfish no instalado", allow_module_level=True)

CFG = Config(engine=EngineConfig(depth=10, threads=1, hash_mb=16))

BLUNDER_GAME = """[Event "t"]
[Date "2026.03.01"]
[White "fjcorreaa"]
[Black "rival"]
[Result "0-1"]

1. f3 e5 2. g4 Qh4# 0-1
"""

MATE_MISSED_GAME = """[Event "t"]
[Date "2026.03.02"]
[White "rival"]
[Black "fjcorreaa"]
[Result "1-0"]

1. f3 e5 2. g4 d6 3. Nh3 1-0
"""


@pytest.fixture(scope="module")
def engine():
    with open_engine(CFG.engine) as opened:
        yield opened


def _analyze(engine, pgn_text, tmp_path):
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    return analyze_game(engine, game, CFG, build_limit(CFG.engine), tmp_path / "t.pgn")


def test_fools_mate_marks_white_errors_and_player_color(engine, tmp_path):
    analysis = _analyze(engine, BLUNDER_GAME, tmp_path)

    assert analysis["player"] == {"name": "fjcorreaa", "color": "white", "result": "loss"}
    white = [m for m in analysis["moves"] if m["color"] == "white"]
    assert white[1]["san"] == "g4"
    assert white[1]["classification"] == "blunder"
    assert "allowed_mate" in white[1]["flags"]
    assert white[1]["best_san"] != "g4"

    mating_move = analysis["moves"][-1]
    assert mating_move["san"] == "Qh4#"
    assert mating_move["classification"] == "best"
    assert analysis["summary"]["white"]["counts"]["blunder"] >= 1


def test_every_position_is_analyzed_once(engine, tmp_path):
    analysis = _analyze(engine, BLUNDER_GAME, tmp_path)
    assert len(analysis["moves"]) == 4
    assert [m["ply"] for m in analysis["moves"]] == [1, 2, 3, 4]


def test_aggregate_over_real_analysis(engine, tmp_path):
    analyses = [
        _analyze(engine, BLUNDER_GAME, tmp_path),
        _analyze(engine, MATE_MISSED_GAME, tmp_path),
    ]
    result = aggregate(analyses)

    assert result["games_analyzed"] == 2
    assert result["record"] == {"wins": 0, "draws": 0, "losses": 2, "unknown": 0}
    assert result["overall"]["blunders"] >= 1
    assert result["critical_moments"][0]["win_loss"] >= 15.0
