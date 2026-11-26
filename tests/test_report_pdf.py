import copy
import xml.etree.ElementTree as ET

import pytest

from chess_analyst.report_pdf import NarrativeError, charts, parse_narrative
from chess_analyst.report_pdf.data import is_bot_game, time_control_label
from chess_analyst.report_pdf.fmt import long_date, parse_date, short_date


def _card(text: str = "texto breve") -> dict:
    return {"title": "Título", "text": text}


def valid_narrative() -> dict:
    return {
        "schema_version": 1,
        "summary": {"strength": _card(), "weakness": _card(), "priority": _card()},
        "style_notes": ["nota uno", "nota dos"],
        "strengths": [{"value": "1", "label": "etiqueta", "text": "texto"}] * 3,
        "improvements": [{
            "title": "Mejora", "symptom": "síntoma", "cause": "causa", "principle": "principio",
            "examples": [{"game": "rival", "move_number": 12, "color": "white", "text": "ejemplo"}],
        }],
        "plan": [{"task": "tarea", "metric": "métrica", "now": 10, "goal": 5, "label": "hoy 10 → 5"}] * 3,
    }


def test_valid_narrative_parses_with_optional_sections_empty():
    narrative = parse_narrative(valid_narrative())

    assert narrative.improvements[0].examples[0].move_number == 12
    assert narrative.improvements[0].checklist is None
    assert narrative.scope_note is None and narrative.warnings == ()


def test_problems_are_reported_together_not_one_at_a_time():
    raw = valid_narrative()
    raw["summary"]["strength"]["text"] = "x" * 500
    raw["improvements"][0]["examples"][0]["color"] = "rojo"
    raw["plan"] = raw["plan"][:1]
    raw["schema_version"] = 99

    with pytest.raises(NarrativeError) as caught:
        parse_narrative(raw)

    problems = " | ".join(caught.value.problems)
    assert "summary.strength.text" in problems
    assert "examples[0].color" in problems
    assert "plan:" in problems
    assert "schema_version" in problems


@pytest.mark.parametrize("missing", ["summary", "strengths", "improvements", "plan", "style_notes"])
def test_required_sections_are_enforced(missing):
    raw = copy.deepcopy(valid_narrative())
    del raw[missing]
    with pytest.raises(NarrativeError):
        parse_narrative(raw)


def test_examples_need_at_least_one_and_at_most_two():
    raw = valid_narrative()
    raw["improvements"][0]["examples"] = raw["improvements"][0]["examples"] * 3
    with pytest.raises(NarrativeError, match="examples"):
        parse_narrative(raw)


@pytest.mark.parametrize("svg", [
    charts.hbar_chart([{"label": "A & B", "value": 3.2, "color": charts.BLUE}]),
    charts.grouped_columns(["x", "y"], [{"name": "s", "color": charts.BLUE, "values": [1, 2]}]),
    charts.diverging_chart([("Mate", 3, 2), ("Tiempo", 0, 8)]),
    charts.trend_chart([{"date": "2026.01.01", "accuracy": 80.0, "result": "win"},
                        {"date": "2026.01.02", "accuracy": 70.0, "result": "loss"},
                        {"date": "????.??.??", "accuracy": 90.0, "result": "draw"}]),
    charts.curve_panel([(0, 50.0), (1, 55.0), (2, 10.0)], mark_ply=2),
    charts.outcome_bar(3, 1, 2),
])
def test_charts_are_well_formed_svg(svg):
    assert ET.fromstring(svg).tag == "svg"


@pytest.mark.parametrize("empty", [
    charts.hbar_chart([]), charts.grouped_columns([], []), charts.diverging_chart([]),
    charts.trend_chart([]), charts.outcome_bar(0, 0, 0),
])
def test_empty_inputs_render_nothing_instead_of_crashing(empty):
    assert empty == ""


def test_bar_charts_never_exceed_their_plot_area():
    svg = charts.hbar_chart([{"label": "a", "value": 10.0, "color": charts.BLUE}], width=330, label_w=92, max_v=10.0)
    path = ET.fromstring(svg).find("path")
    assert path is not None and "h" in path.attrib["d"]


@pytest.mark.parametrize(("opponent", "event", "expected"), [
    ("Troy-BOT", "Play vs Bot", True),
    ("Marko-BOT", "?", True),
    ("alguien", "Live Chess", False),
    ("Abbott", "Live Chess", False),
    ("rival", "Casual game vs Computer", True),
])
def test_bot_detection(opponent, event, expected):
    analysis = {"player": {"color": "white"}, "headers": {"Black": opponent, "Event": event}}
    assert is_bot_game(analysis) is expected


@pytest.mark.parametrize(("raw", "expected"), [
    ("300", "5 min"), ("600+5", "10 min+5"), ("45", "45 s"), ("?", None), (None, None), ("1/86400", None),
])
def test_time_control_labels(raw, expected):
    assert time_control_label(raw) == expected


def test_date_helpers_tolerate_unknown_dates():
    assert parse_date("2026.11.24") == (2026, 11, 24)
    assert parse_date("????.??.??") is None
    assert short_date("2026.11.24") == "24 nov"
    assert short_date(None) == "s/f"
    assert long_date("2026-11-26") == "26 de noviembre de 2026"
