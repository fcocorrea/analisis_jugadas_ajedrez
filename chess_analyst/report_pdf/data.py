from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from ..stats import aggregate
from .fmt import parse_date

BOT_NAME = re.compile(r"(^|[-_ .])bot$|stockfish|computer", re.IGNORECASE)
BOT_EVENT = re.compile(r"\bvs\.? (bot|computer|ai)\b|\bbot\b", re.IGNORECASE)
TIME_CONTROL = re.compile(r"(\d+)(?:\+(\d+))?")
HIGH_WIN_PERCENT = 80.0
ADVANTAGE_PERCENT = 65.0
DISADVANTAGE_PERCENT = 35.0
HEATMAP_MIN_MOVES = 40
PROXY_MIN_GAMES = 3
MAX_OPENING_ROWS = 8
MAX_TIME_GROUPS = 3
TOP_CRITICAL = 10
TOP_CURVES = 3
TOP_BEST_GAMES = 6

TERMINATION_RULES = (
    ("Tiempo", re.compile(r"tiempo|\btime\b", re.IGNORECASE)),
    ("Abandono", re.compile(r"abandono|resign", re.IGNORECASE)),
    ("Desistimiento", re.compile(r"desistimiento|abandon", re.IGNORECASE)),
    ("Jaque mate", re.compile(r"mate", re.IGNORECASE)),
)


class ReportDataError(ValueError):
    pass


@dataclass(frozen=True)
class Group:
    label: str
    analyses: list[dict[str, Any]]
    stats: dict[str, Any]
    own_elo: str | None
    opponent_elo: str | None
    colors: str


@dataclass
class ReportData:
    player: str
    games: list[dict[str, Any]]
    stats: dict[str, Any]
    bots: Group | None
    humans: Group | None
    time_groups: list[Group]
    composition: list[Group]
    terminations: list[tuple[str, int, int]]
    reached_high: dict[str, int]
    reached_high_time_losses: int
    best_games: list[dict[str, Any]]
    comeback: dict[str, Any] | None
    heatmap: dict[tuple[str, str], tuple[int, int]]
    critical: list[dict[str, Any]]
    curve_games: list[dict[str, Any]]
    opening_rows: list[dict[str, Any]]
    opening_named: bool
    first_date: str | None
    last_date: str | None
    n_days: int
    sites: set[str]
    engine_name: str
    depths: set[str] = field(default_factory=set)
    low_clock_seconds: float = 60.0


def own_header(analysis: dict[str, Any], key: str) -> str | None:
    side = "White" if analysis["player"]["color"] == "white" else "Black"
    return analysis["headers"].get(f"{side}{key}")


def opponent_header(analysis: dict[str, Any], key: str) -> str | None:
    side = "Black" if analysis["player"]["color"] == "white" else "White"
    return analysis["headers"].get(f"{side}{key}")


def is_bot_game(analysis: dict[str, Any]) -> bool:
    name = opponent_header(analysis, "") or ""
    event = analysis["headers"].get("Event", "")
    return bool(BOT_NAME.search(name) or BOT_EVENT.search(event))


def time_control_label(raw: str | None) -> str | None:
    match = TIME_CONTROL.fullmatch(raw or "")
    if not match:
        return None
    base, increment = int(match.group(1)), int(match.group(2) or 0)
    label = f"{base // 60} min" if base % 60 == 0 else f"{base} s"
    return f"{label}+{increment}" if increment else label


def _elo_range(analyses: list[dict[str, Any]], reader) -> str | None:
    values = [int(v) for a in analyses if (v := reader(a, "Elo")) and v.isdigit()]
    if not values:
        return None
    low, high = min(values), max(values)
    return str(low) if low == high else f"{low}–{high}"


def _color_label(analyses: list[dict[str, Any]]) -> str:
    counts = Counter(a["player"]["color"] for a in analyses)
    if len(counts) == 1:
        return "todas con blancas" if "white" in counts else "todas con negras"
    return f"{counts['white']} blancas, {counts['black']} negras"


def _group(label: str, analyses: list[dict[str, Any]], low_clock: float) -> Group:
    return Group(
        label=label,
        analyses=analyses,
        stats=aggregate(analyses, top_n=TOP_CRITICAL, low_clock_seconds=low_clock),
        own_elo=_elo_range(analyses, own_header),
        opponent_elo=_elo_range(analyses, opponent_header),
        colors=_color_label(analyses),
    )


def _game_date(analysis: dict[str, Any]) -> str | None:
    headers = analysis["headers"]
    return headers.get("UTCDate") or headers.get("Date")


def _terminations(games: list[dict[str, Any]]) -> list[tuple[str, int, int]]:
    tally: dict[str, list[int]] = {name: [0, 0] for name, _ in TERMINATION_RULES}
    for analysis in games:
        result = analysis["player"]["result"]
        text = analysis["headers"].get("Termination", "")
        if result not in ("win", "loss") or not text:
            continue
        for name, pattern in TERMINATION_RULES:
            if pattern.search(text):
                tally[name][0 if result == "win" else 1] += 1
                break
    order = ("Jaque mate", "Abandono", "Tiempo", "Desistimiento")
    return [(n, tally[n][0], tally[n][1]) for n in order if any(tally[n])]


def _heatmap(games: list[dict[str, Any]]) -> dict[tuple[str, str], tuple[int, int]]:
    cells: dict[tuple[str, str], list[int]] = {}
    for analysis in games:
        color = analysis["player"]["color"]
        for move in analysis["moves"]:
            if move["color"] != color:
                continue
            win = move["win_before"]
            state = "advantage" if win >= ADVANTAGE_PERCENT else "disadvantage" if win <= DISADVANTAGE_PERCENT else "equal"
            cell = cells.setdefault((state, move["phase"]), [0, 0])
            cell[0] += 1
            cell[1] += move["classification"] in ("mistake", "blunder")
    return {key: (v[0], v[1]) for key, v in cells.items()}


def _proxy_label(analysis: dict[str, Any]) -> tuple[str, str]:
    moves = analysis["moves"]
    first = moves[0]["san"]
    reply = moves[1]["san"] if len(moves) > 1 else ""
    return first, reply


def _opening_rows(games: list[dict[str, Any]], stats: dict[str, Any], low_clock: float
                  ) -> tuple[list[dict[str, Any]], bool]:
    named = any((a["opening"].get("name") or a["opening"].get("eco")) for a in games)
    if named:
        rows = [
            {"label": row["opening"], "color": "—", "games": row["games"], "record": row["record"],
             "score": row["score_percent"], "accuracy": row["opening_phase"]["accuracy"],
             "severe": row["opening_phase"]["severe_errors_per_100_moves"]}
            for row in stats["openings"][:MAX_OPENING_ROWS]
        ]
        return rows, True

    keyed: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    raw_counts: Counter[tuple[str, str, str]] = Counter()
    for analysis in games:
        first, reply = _proxy_label(analysis)
        raw_counts[(analysis["player"]["color"], first, reply)] += 1
    for analysis in games:
        color = analysis["player"]["color"]
        first, reply = _proxy_label(analysis)
        label = f"1.{first} {reply}".strip() if raw_counts[(color, first, reply)] >= PROXY_MIN_GAMES else f"1.{first} otras"
        keyed.setdefault((color, first, label), []).append(analysis)

    rows = []
    for (color, _, label), subset in keyed.items():
        sub = aggregate(subset, top_n=0, low_clock_seconds=low_clock)
        phase = sub["by_phase"]["opening"]
        rows.append({
            "label": label, "color": "Blancas" if color == "white" else "Negras", "games": len(subset),
            "record": sub["record"], "score": sub["score_percent"], "accuracy": phase["accuracy"],
            "severe": phase["severe_errors_per_100_moves"],
        })
    rows.sort(key=lambda r: r["games"], reverse=True)
    return rows[:MAX_OPENING_ROWS], False


def _find_move(analysis: dict[str, Any], ply: int) -> dict[str, Any]:
    return next(m for m in analysis["moves"] if m["ply"] == ply)


def player_curve(analysis: dict[str, Any]) -> list[tuple[int, float]]:
    color = analysis["player"]["color"]
    first = analysis["moves"][0]
    start = first["win_before"] if first["color"] == color else 100 - first["win_before"]
    points = [(0, start)]
    for move in analysis["moves"]:
        value = move["win_after"] if move["color"] == color else 100 - move["win_after"]
        points.append((move["ply"], value))
    return points


def build_report_data(analyses: list[dict[str, Any]], low_clock_seconds: float = 60.0) -> ReportData:
    games = sorted((a for a in analyses if a["player"]["color"]),
                   key=lambda a: (_game_date(a) or "", a["headers"].get("UTCTime", "")))
    if not games:
        raise ReportDataError("Ninguna partida contiene al jugador configurado: no hay nada que reportar.")
    by_id = {a["game_id"]: a for a in games}
    stats = aggregate(games, top_n=TOP_CRITICAL, low_clock_seconds=low_clock_seconds)

    bot_games = [a for a in games if is_bot_game(a)]
    human_games = [a for a in games if not is_bot_game(a)]
    bots = _group("Bots", bot_games, low_clock_seconds) if bot_games else None
    humans = _group("Humanos", human_games, low_clock_seconds) if human_games and bot_games else None

    by_time: dict[str, list[dict[str, Any]]] = {}
    for analysis in human_games:
        label = time_control_label(analysis["headers"].get("TimeControl"))
        if label:
            by_time.setdefault(label, []).append(analysis)
    top_time = sorted(by_time.items(), key=lambda kv: len(kv[1]), reverse=True)[:MAX_TIME_GROUPS]
    time_groups = [_group(f"Humanos · {label}", subset, low_clock_seconds) for label, subset in top_time]
    if not bots and len(time_groups) == 1:
        time_groups = []

    composition = ([bots] if bots else []) + time_groups
    untimed = [a for a in human_games if not time_control_label(a["headers"].get("TimeControl"))]
    if untimed and (bots or time_groups):
        composition.append(_group("Humanos · ritmo desconocido", untimed, low_clock_seconds))
    if not composition:
        composition = [_group("Todas las partidas", games, low_clock_seconds)]

    reached = {"win": 0, "draw": 0, "loss": 0}
    reached_time_losses = 0
    for analysis in games:
        trajectory = analysis["summary"]["player_trajectory"]
        if trajectory and trajectory["max_win_percent"] >= HIGH_WIN_PERCENT:
            result = analysis["player"]["result"] or "draw"
            reached[result] += 1
            if result == "loss" and TERMINATION_RULES[0][1].search(analysis["headers"].get("Termination", "")):
                reached_time_losses += 1

    best = sorted(stats["games"], key=lambda g: -g["accuracy"])[:TOP_BEST_GAMES]

    comeback = None
    saved = sorted(stats["saved_games"], key=lambda s: (s["result"] != "win", s["min_win_percent"]))
    if saved:
        comeback = {"analysis": by_id[saved[0]["game_id"]], "min_win_percent": saved[0]["min_win_percent"],
                    "result": saved[0]["result"]}

    critical = []
    for moment in stats["critical_moments"][:TOP_CRITICAL]:
        analysis = by_id[moment["game_id"]]
        critical.append({"analysis": analysis, "move": _find_move(analysis, moment["ply"])})

    curve_games, seen = [], set()
    for item in critical:
        gid = item["analysis"]["game_id"]
        if gid not in seen and len(curve_games) < TOP_CURVES:
            seen.add(gid)
            curve_games.append(item)

    opening_rows, opening_named = _opening_rows(games, stats, low_clock_seconds)

    dates = sorted(d for a in games if (d := _game_date(a)) and parse_date(d))
    sites = {s for a in games if (s := a["headers"].get("Site")) and s != "?"}
    depths = {str(a["engine"]["depth"] or f"{a['engine']['movetime']}s") for a in games}

    return ReportData(
        player=stats["player"], games=games, stats=stats, bots=bots, humans=humans,
        time_groups=time_groups, composition=composition, terminations=_terminations(games),
        reached_high=reached, reached_high_time_losses=reached_time_losses, best_games=best, comeback=comeback, heatmap=_heatmap(games),
        critical=critical, curve_games=curve_games, opening_rows=opening_rows, opening_named=opening_named,
        first_date=dates[0] if dates else None, last_date=dates[-1] if dates else None,
        n_days=len(set(dates)), sites=sites, engine_name=games[0]["engine"]["name"], depths=depths,
        low_clock_seconds=low_clock_seconds,
    )
