import json
from pathlib import Path

from chess_analyst.library import plan_import, rewrite_without_duplicates, write_new_games

GAME_A = """[Event "A"]
[Date "2026.02.01"]
[White "fjcorreaa"]
[Black "uno"]
[Result "1-0"]

1. e4 e5 2. Nf3 Nc6 1-0
"""

GAME_B = """[Event "B"]
[Date "2026.02.02"]
[White "dos"]
[Black "fjcorreaa"]
[Result "0-1"]

1. d4 d5 2. c4 e6 0-1
"""

GAME_C = """[Event "C"]
[Date "2026.02.03"]
[White "fjcorreaa"]
[Black "tres"]
[Result "1/2-1/2"]

1. c4 e5 2. Nc3 Nf6 1/2-1/2
"""


def _setup(tmp_path: Path) -> tuple[Path, Path]:
    pgn_dir, analysis_dir = tmp_path / "pgn", tmp_path / "analysis"
    pgn_dir.mkdir()
    analysis_dir.mkdir()
    return pgn_dir, analysis_dir


def test_external_pgn_only_imports_games_missing_from_pgn_dir(tmp_path):
    pgn_dir, analysis_dir = _setup(tmp_path)
    (pgn_dir / "existente.pgn").write_text(GAME_A, encoding="utf-8")
    incoming = tmp_path / "nuevo.pgn"
    incoming.write_text(GAME_A + "\n" + GAME_B, encoding="utf-8")

    plan = plan_import(incoming, pgn_dir, analysis_dir)

    assert not plan.in_place
    assert len(plan.new_games) == 1 and len(plan.duplicates) == 1
    assert "existente.pgn" in plan.duplicates[0][1]

    target = write_new_games(plan, pgn_dir)
    assert target is not None and target.name == "nuevo.pgn"
    assert "dos" in target.read_text(encoding="utf-8")
    assert "uno" not in target.read_text(encoding="utf-8")


def test_games_already_analyzed_count_as_existing_even_without_their_pgn(tmp_path):
    pgn_dir, analysis_dir = _setup(tmp_path)
    seed = tmp_path / "seed.pgn"
    seed.write_text(GAME_A, encoding="utf-8")
    seeded = plan_import(seed, pgn_dir, analysis_dir)
    (analysis_dir / "x.json").write_text(json.dumps({"game_id": seeded.new_ids[0]}), encoding="utf-8")

    plan = plan_import(seed, pgn_dir, analysis_dir)

    assert plan.new_games == []
    assert plan.duplicates[0][1].startswith("análisis")
    assert write_new_games(plan, pgn_dir) is None


def test_duplicates_inside_the_same_file_are_collapsed(tmp_path):
    pgn_dir, analysis_dir = _setup(tmp_path)
    incoming = tmp_path / "doble.pgn"
    incoming.write_text(GAME_A + "\n" + GAME_A, encoding="utf-8")

    plan = plan_import(incoming, pgn_dir, analysis_dir)

    assert len(plan.new_games) == 1
    assert plan.duplicates[0][1] == "el mismo archivo"


def test_file_already_in_pgn_dir_is_compared_against_the_others(tmp_path):
    pgn_dir, analysis_dir = _setup(tmp_path)
    (pgn_dir / "viejo.pgn").write_text(GAME_A, encoding="utf-8")
    dropped = pgn_dir / "recien_copiado.pgn"
    dropped.write_text(GAME_A + "\n" + GAME_C, encoding="utf-8")

    plan = plan_import(dropped, pgn_dir, analysis_dir)

    assert plan.in_place
    assert len(plan.new_games) == 1 and len(plan.duplicates) == 1

    rewrite_without_duplicates(plan)
    content = dropped.read_text(encoding="utf-8")
    assert "tres" in content and "uno" not in content


def test_name_collisions_do_not_overwrite_existing_files(tmp_path):
    pgn_dir, analysis_dir = _setup(tmp_path)
    (pgn_dir / "nuevo.pgn").write_text(GAME_A, encoding="utf-8")
    incoming = tmp_path / "nuevo.pgn"
    incoming.write_text(GAME_B, encoding="utf-8")

    target = write_new_games(plan_import(incoming, pgn_dir, analysis_dir), pgn_dir)

    assert target is not None and target.name == "nuevo_2.pgn"
    assert "uno" in (pgn_dir / "nuevo.pgn").read_text(encoding="utf-8")
