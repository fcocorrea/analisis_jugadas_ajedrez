from pathlib import Path

import chess.pgn
import pytest

from chess_analyst.analyzer import analyze_game
from chess_analyst.config import PROJECT_ROOT, Config, EngineConfig
from chess_analyst.engine import EngineNotFoundError, build_limit, find_stockfish, open_engine
from chess_analyst.report_pdf import (
    BrowserNotFoundError, ReportDataError, build_report_data, find_browser, parse_narrative, render_report,
)
from chess_analyst.report_pdf.boards import ExampleError
from chess_analyst.report_pdf.pages import PageBuilder

try:
    find_stockfish()
except EngineNotFoundError:
    pytest.skip("Stockfish no instalado", allow_module_level=True)

CFG = Config(engine=EngineConfig(depth=8, threads=1, hash_mb=16))
EXAMPLES = PROJECT_ROOT / "examples"


def _narrative(game_fragment: str = "rival_ejemplo_", move_number: int = 12) -> dict:
    card = {"title": "Título", "text": "Texto de prueba."}
    return {
        "schema_version": 1,
        "summary": {"strength": card, "weakness": card, "priority": card},
        "style_notes": ["Primera nota.", "Segunda nota."],
        "strengths": [{"value": str(i), "label": "dato", "text": "texto"} for i in range(3)],
        "improvements": [{
            "title": "Mejora", "symptom": "síntoma", "cause": "causa", "principle": "principio",
            "examples": [{"game": game_fragment, "move_number": move_number, "color": "white", "text": "explicación"}],
        }],
        "plan": [{"task": "tarea", "metric": "métrica", "now": 8, "goal": 4, "label": "hoy 8 → 4"}] * 3,
    }


@pytest.fixture(scope="module")
def analyses():
    result = []
    with open_engine(CFG.engine) as engine:
        for pgn in sorted(EXAMPLES.glob("*.pgn")):
            with pgn.open(encoding="utf-8") as handle:
                while (game := chess.pgn.read_game(handle)) is not None:
                    result.append(analyze_game(engine, game, CFG, build_limit(CFG.engine), pgn))
    return result


def test_report_data_handles_a_tiny_sample(analyses):
    data = build_report_data(analyses)

    assert len(data.games) == 2
    assert data.bots is None and data.humans is None
    assert data.composition[0].label == "Todas las partidas"
    assert data.opening_named
    assert {row["label"] for row in data.opening_rows} == {"Italian Game", "Queen's Gambit Declined"}
    assert data.critical and all("best_uci" in item["move"] for item in data.critical)


def test_openings_fall_back_to_first_moves_when_headers_are_missing(analyses):
    stripped = [dict(a, opening={"eco": None, "name": None}) for a in analyses]
    data = build_report_data(stripped)

    assert not data.opening_named
    assert {row["label"] for row in data.opening_rows} == {"1.e4 otras", "1.d4 otras"}
    assert all(row["color"] in ("Blancas", "Negras") for row in data.opening_rows)


def test_report_data_requires_the_player_to_be_present(analyses):
    foreign = [dict(a, player={"name": "otro", "color": None, "result": None}) for a in analyses]
    with pytest.raises(ReportDataError):
        build_report_data(foreign)


def test_every_page_builds_and_improvement_example_is_resolved(analyses):
    data = build_report_data(analyses)
    pages = PageBuilder(data, parse_narrative(_narrative()), "2026-01-15").all_pages()

    assert len(pages) == 4 + 1 + 3
    assert all(page.lstrip().startswith("<section") for page in pages)
    assert "Mejor" in pages[4] and "data:image/svg+xml;base64" in pages[4]


def test_ambiguous_or_missing_examples_fail_with_a_clear_message(analyses):
    data = build_report_data(analyses)
    builder = lambda raw: PageBuilder(data, parse_narrative(raw), "2026-01-15")
    with pytest.raises(ExampleError, match="0 partidas"):
        builder(_narrative("no_existe")).improvement(0)
    with pytest.raises(ExampleError, match="2 partidas"):
        builder(_narrative("fjcorreaa")).improvement(0)
    with pytest.raises(ExampleError, match="no existe la jugada"):
        builder(_narrative(move_number=99)).improvement(0)


def test_pdf_is_rendered_without_layout_overflow(analyses, tmp_path):
    try:
        find_browser()
    except BrowserNotFoundError:
        pytest.skip("Chrome/Edge no disponible")

    target = Path(tmp_path) / "reporte.pdf"
    result = render_report(analyses, parse_narrative(_narrative()), target, "2026-01-15")

    assert target.read_bytes().startswith(b"%PDF")
    assert result.overflow == {}, result.overflow_messages()

    first_size = target.stat().st_size
    render_report(analyses, parse_narrative(_narrative()), target, "2026-01-15")
    assert target.stat().st_size > 0 and abs(target.stat().st_size - first_size) < first_size
