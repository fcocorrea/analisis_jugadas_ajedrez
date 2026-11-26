import io

import chess
import chess.pgn
import pytest

from chess_analyst.pgn_io import (
    collect_pgn_files,
    game_id,
    iter_games,
    opening_info,
    player_color,
)

PGN = """[Event "Test"]
[Date "2026.02.01"]
[White "FJCorreaA"]
[Black "otro"]
[Result "1-0"]
[ECOUrl "https://www.chess.com/openings/Italian-Game-Giuoco-Piano-4.c3-Nf6"]

1. e4 e5 2. Nf3 Nc6 1-0
"""


def _game(text: str = PGN) -> chess.pgn.Game:
    game = chess.pgn.read_game(io.StringIO(text))
    assert game is not None
    return game


def test_player_color_ignores_case():
    assert player_color(_game(), "fjcorreaa") == chess.WHITE
    assert player_color(_game(PGN.replace("FJCorreaA", "x").replace("otro", "fjcorreaa")), "fjcorreaa") == chess.BLACK


def test_player_color_is_none_when_absent_or_ambiguous():
    assert player_color(_game(), "nadie") is None
    mirror = PGN.replace("otro", "FJCorreaA")
    assert player_color(_game(mirror), "fjcorreaa") is None


def test_game_id_is_stable_and_sensitive_to_moves():
    first = game_id(_game())
    assert first == game_id(_game())
    assert first != game_id(_game(PGN.replace("2. Nf3 Nc6", "2. Nc3 Nc6")))
    assert first.startswith("2026-02-01_FJCorreaA_vs_otro_")


def test_opening_falls_back_to_chesscom_slug():
    info = opening_info(_game())
    assert info == {"eco": None, "name": "Italian Game Giuoco Piano"}


def test_iter_games_skips_header_only_games(tmp_path):
    path = tmp_path / "mixed.pgn"
    path.write_text('[Event "vacía"]\n\n*\n\n' + PGN, encoding="utf-8")
    assert len(list(iter_games(path))) == 1


def test_collect_pgn_files_expands_directories_and_globs(tmp_path):
    (tmp_path / "a.pgn").write_text(PGN, encoding="utf-8")
    nested = tmp_path / "sub"
    nested.mkdir()
    (nested / "b.pgn").write_text(PGN, encoding="utf-8")
    (nested / "ignorado.txt").write_text("x", encoding="utf-8")

    assert [p.name for p in collect_pgn_files([str(tmp_path)])] == ["a.pgn", "b.pgn"]
    assert [p.name for p in collect_pgn_files([str(tmp_path / "*.pgn")])] == ["a.pgn"]


def test_collect_pgn_files_rejects_missing_paths(tmp_path):
    with pytest.raises(FileNotFoundError):
        collect_pgn_files([str(tmp_path / "no_existe.pgn")])
