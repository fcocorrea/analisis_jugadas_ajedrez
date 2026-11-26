from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
MAX_STRENGTHS = 6
MAX_IMPROVEMENTS = 3
MAX_EXAMPLES = 2
MAX_PLAN = 6
MAX_STYLE_NOTES = 5
MAX_OPENING_NOTES = 3
MAX_WARNINGS = 4


class NarrativeError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("Narrativa inválida:\n- " + "\n- ".join(problems))


@dataclass(frozen=True)
class Card:
    title: str
    text: str


@dataclass(frozen=True)
class Strength:
    value: str
    label: str
    text: str


@dataclass(frozen=True)
class ExampleRef:
    game: str
    move_number: int
    color: str
    text: str
    title: str | None = None


@dataclass(frozen=True)
class Step:
    title: str
    text: str


@dataclass(frozen=True)
class Checklist:
    title: str
    steps: tuple[Step, ...]
    note: str | None


@dataclass(frozen=True)
class Improvement:
    title: str
    symptom: str
    cause: str
    principle: str
    examples: tuple[ExampleRef, ...]
    checklist: Checklist | None


@dataclass(frozen=True)
class PlanItem:
    task: str
    metric: str
    now: float
    goal: float
    label: str


@dataclass(frozen=True)
class Advisory:
    title: str
    text: str


@dataclass(frozen=True)
class Narrative:
    strength: Card
    weakness: Card
    priority: Card
    scope_note: str | None
    phase_note: str | None
    state_note: str | None
    style_notes: tuple[str, ...]
    strengths: tuple[Strength, ...]
    comeback_note: str | None
    improvements: tuple[Improvement, ...]
    opening_notes: tuple[str, ...]
    plan: tuple[PlanItem, ...]
    warnings: tuple[Advisory, ...] = field(default_factory=tuple)
    next_step: str | None = None


class _Reader:
    def __init__(self) -> None:
        self.problems: list[str] = []

    def text(self, raw: Any, path: str, limit: int, required: bool = True) -> str | None:
        if raw is None:
            if required:
                self.problems.append(f"{path}: falta")
            return None
        if not isinstance(raw, str) or not raw.strip():
            self.problems.append(f"{path}: debe ser un texto no vacío")
            return None
        if len(raw) > limit:
            self.problems.append(f"{path}: {len(raw)} caracteres, máximo {limit}")
        return raw.strip()

    def items(self, raw: Any, path: str, low: int, high: int) -> list[Any]:
        if raw is None and low == 0:
            return []
        if not isinstance(raw, list):
            self.problems.append(f"{path}: debe ser una lista")
            return []
        if not low <= len(raw) <= high:
            self.problems.append(f"{path}: {len(raw)} elementos, se esperan entre {low} y {high}")
        return raw[:high]

    def mapping(self, raw: Any, path: str) -> dict[str, Any]:
        if isinstance(raw, dict):
            return raw
        self.problems.append(f"{path}: debe ser un objeto")
        return {}

    def number(self, raw: Any, path: str) -> float:
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            self.problems.append(f"{path}: debe ser un número")
            return 0.0
        return float(raw)


def _card(reader: _Reader, raw: Any, path: str) -> Card:
    data = reader.mapping(raw, path)
    return Card(reader.text(data.get("title"), f"{path}.title", 70) or "",
                reader.text(data.get("text"), f"{path}.text", 240) or "")


def _example(reader: _Reader, raw: Any, path: str) -> ExampleRef:
    data = reader.mapping(raw, path)
    color = data.get("color")
    if color not in ("white", "black"):
        reader.problems.append(f"{path}.color: debe ser 'white' o 'black'")
    move_number = data.get("move_number")
    if isinstance(move_number, bool) or not isinstance(move_number, int) or move_number < 1:
        reader.problems.append(f"{path}.move_number: debe ser un entero positivo")
        move_number = 1
    return ExampleRef(
        game=reader.text(data.get("game"), f"{path}.game", 80) or "",
        move_number=move_number, color=color or "white",
        text=reader.text(data.get("text"), f"{path}.text", 320) or "",
        title=reader.text(data.get("title"), f"{path}.title", 60, required=False),
    )


def _checklist(reader: _Reader, raw: Any, path: str) -> Checklist | None:
    if raw is None:
        return None
    data = reader.mapping(raw, path)
    steps = tuple(
        Step(reader.text(s.get("title") if isinstance(s, dict) else None, f"{path}.steps[{i}].title", 24) or "",
             reader.text(s.get("text") if isinstance(s, dict) else None, f"{path}.steps[{i}].text", 80) or "")
        for i, s in enumerate(reader.items(data.get("steps"), f"{path}.steps", 2, 4))
    )
    return Checklist(reader.text(data.get("title"), f"{path}.title", 70) or "", steps,
                     reader.text(data.get("note"), f"{path}.note", 220, required=False))


def _improvement(reader: _Reader, raw: Any, path: str) -> Improvement:
    data = reader.mapping(raw, path)
    examples = tuple(_example(reader, e, f"{path}.examples[{i}]")
                     for i, e in enumerate(reader.items(data.get("examples"), f"{path}.examples", 1, MAX_EXAMPLES)))
    return Improvement(
        title=reader.text(data.get("title"), f"{path}.title", 70) or "",
        symptom=reader.text(data.get("symptom"), f"{path}.symptom", 320) or "",
        cause=reader.text(data.get("cause"), f"{path}.cause", 220) or "",
        principle=reader.text(data.get("principle"), f"{path}.principle", 240) or "",
        examples=examples,
        checklist=_checklist(reader, data.get("checklist"), f"{path}.checklist"),
    )


def parse_narrative(raw: Any) -> Narrative:
    reader = _Reader()
    data = reader.mapping(raw, "narrativa")
    if data.get("schema_version") != SCHEMA_VERSION:
        reader.problems.append(f"schema_version: debe ser {SCHEMA_VERSION}")
    summary = reader.mapping(data.get("summary"), "summary")

    strengths = tuple(
        Strength(reader.text(s.get("value") if isinstance(s, dict) else None, f"strengths[{i}].value", 9) or "",
                 reader.text(s.get("label") if isinstance(s, dict) else None, f"strengths[{i}].label", 42) or "",
                 reader.text(s.get("text") if isinstance(s, dict) else None, f"strengths[{i}].text", 200) or "")
        for i, s in enumerate(reader.items(data.get("strengths"), "strengths", 3, MAX_STRENGTHS))
    )
    plan = []
    for i, p in enumerate(reader.items(data.get("plan"), "plan", 3, MAX_PLAN)):
        p = reader.mapping(p, f"plan[{i}]")
        plan.append(PlanItem(
            task=reader.text(p.get("task"), f"plan[{i}].task", 170) or "",
            metric=reader.text(p.get("metric"), f"plan[{i}].metric", 70) or "",
            now=reader.number(p.get("now"), f"plan[{i}].now"),
            goal=reader.number(p.get("goal"), f"plan[{i}].goal"),
            label=reader.text(p.get("label"), f"plan[{i}].label", 60) or "",
        ))
    warnings = []
    for i, w in enumerate(reader.items(data.get("warnings"), "warnings", 0, MAX_WARNINGS)):
        w = reader.mapping(w, f"warnings[{i}]")
        warnings.append(Advisory(reader.text(w.get("title"), f"warnings[{i}].title", 40) or "",
                                reader.text(w.get("text"), f"warnings[{i}].text", 340) or ""))

    narrative = Narrative(
        strength=_card(reader, summary.get("strength"), "summary.strength"),
        weakness=_card(reader, summary.get("weakness"), "summary.weakness"),
        priority=_card(reader, summary.get("priority"), "summary.priority"),
        scope_note=reader.text(data.get("scope_note"), "scope_note", 260, required=False),
        phase_note=reader.text(data.get("phase_note"), "phase_note", 220, required=False),
        state_note=reader.text(data.get("state_note"), "state_note", 220, required=False),
        style_notes=tuple(reader.text(n, f"style_notes[{i}]", 230) or ""
                          for i, n in enumerate(reader.items(data.get("style_notes"), "style_notes", 2, MAX_STYLE_NOTES))),
        strengths=strengths,
        comeback_note=reader.text(data.get("comeback_note"), "comeback_note", 260, required=False),
        improvements=tuple(_improvement(reader, imp, f"improvements[{i}]")
                           for i, imp in enumerate(reader.items(data.get("improvements"), "improvements", 1, MAX_IMPROVEMENTS))),
        opening_notes=tuple(reader.text(n, f"opening_notes[{i}]", 260) or ""
                            for i, n in enumerate(reader.items(data.get("opening_notes"), "opening_notes", 0, MAX_OPENING_NOTES))),
        plan=tuple(plan),
        warnings=tuple(warnings),
        next_step=reader.text(data.get("next_step"), "next_step", 260, required=False),
    )
    if reader.problems:
        raise NarrativeError(reader.problems)
    return narrative


def load_narrative(path: Path) -> Narrative:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise NarrativeError([f"{path.name}: JSON inválido ({error})"]) from error
    return parse_narrative(raw)
