from __future__ import annotations

from typing import Any

from .scoring import BLUNDER, ERROR_CLASSES, INACCURACY, MISTAKE

CLASS_LABEL = {
    INACCURACY: "imprecisión",
    MISTAKE: "error",
    BLUNDER: "error grave",
}
CLASS_MARK = {INACCURACY: "?!", MISTAKE: "?", BLUNDER: "??"}
PHASE_LABEL = {"opening": "apertura", "middlegame": "medio juego", "endgame": "final"}
COLOR_LABEL = {"white": "Blancas", "black": "Negras"}
OUTCOME_LABEL = {"win": "victoria", "loss": "derrota", "draw": "tablas"}


def _side_label(analysis: dict[str, Any], color: str) -> str:
    headers = analysis["headers"]
    name = headers.get("White" if color == "white" else "Black", "?")
    elo = headers.get("WhiteElo" if color == "white" else "BlackElo")
    return f"{name} ({COLOR_LABEL[color]}{', ' + elo if elo else ''})"


def _selected_colors(analysis: dict[str, Any], side: str) -> list[str]:
    player_color = analysis["player"]["color"]
    if side == "both" or player_color is None:
        return ["white", "black"]
    if side == "player":
        return [player_color]
    return ["black" if player_color == "white" else "white"]


def _format_clock(seconds: float | None) -> str:
    if seconds is None:
        return ""
    minutes, secs = divmod(int(seconds), 60)
    return f" | reloj {minutes}:{secs:02d}"


def _format_moment(move: dict[str, Any]) -> list[str]:
    label = CLASS_LABEL[move["classification"]]
    mark = CLASS_MARK[move["classification"]]
    dots = "." if move["color"] == "white" else "..."
    lines = [
        f"[ply {move['ply']}] {move['move_number']}{dots} {move['san']}{mark} — {label}, "
        f"-{move['win_loss']}% de prob. de ganar | eval {move['eval_before']} → {move['eval_after']} "
        f"| fase: {PHASE_LABEL[move['phase']]}{_format_clock(move['clock_seconds'])}"
    ]
    if "best_san" in move:
        lines.append(f"    Mejor: {move['best_san']} | línea: {' '.join(move['best_line'])}")
    if "punishing_line" in move:
        captured = move.get("refutation_captures")
        extra = f" (captura: {captured})" if captured else ""
        lines.append(f"    Castigo: {' '.join(move['punishing_line'])}{extra}")
    if move["flags"]:
        lines.append(f"    Etiquetas: {', '.join(move['flags'])}")
    lines.append(f"    FEN antes: {move['fen_before']}")
    return lines


def render_digest(analysis: dict[str, Any], side: str = "player", min_class: str = INACCURACY) -> str:
    colors = _selected_colors(analysis, side)
    player = analysis["player"]
    opening = analysis["opening"]
    engine = analysis["engine"]
    effort = f"profundidad {engine['depth']}" if engine["depth"] else f"{engine['movetime']}s por posición"

    lines = [
        f"PARTIDA {analysis['game_id']}",
        f"{_side_label(analysis, 'white')} vs {_side_label(analysis, 'black')} | resultado {analysis['result']}"
        + (f" ({OUTCOME_LABEL[player['result']]} del alumno)" if player["result"] else ""),
        f"Apertura: {opening['eco'] or '?'} {opening['name'] or ''}".rstrip(),
        f"Motor: {engine['name']}, {effort}",
    ]
    if player["color"] is None:
        lines.append(f"AVISO: '{player['name']}' no aparece en los headers; se muestran ambos bandos.")
    if analysis["parse_errors"]:
        lines.append(f"AVISO: errores de parseo del PGN: {'; '.join(analysis['parse_errors'])}")

    trajectory = analysis["summary"]["player_trajectory"]
    if trajectory:
        lines.append(
            f"Trayectoria del alumno: prob. de ganar mínima {trajectory['min_win_percent']}% "
            f"/ máxima {trajectory['max_win_percent']}%"
        )

    minimum = ERROR_CLASSES.index(min_class)
    allowed = set(ERROR_CLASSES[minimum:])
    for color in colors:
        summary = analysis["summary"][color]
        counts = summary["counts"]
        lines += [
            "",
            f"== {_side_label(analysis, color)} ==",
            f"Precisión {summary['accuracy']} | ACPL {summary['acpl']} | "
            f"mejores {counts['best']}, excelentes {counts['excellent']}, buenas {counts['good']}, "
            f"imprecisiones {counts['inaccuracy']}, errores {counts['mistake']}, graves {counts['blunder']}",
        ]
        for phase, data in summary["phases"].items():
            lines.append(
                f"  {PHASE_LABEL[phase]}: {data['moves']} jugadas, precisión {data['accuracy']}, "
                f"imprecisiones {data['inaccuracy']}, errores {data['mistake']}, graves {data['blunder']}"
            )
        time = summary["time"]
        if time["has_clock_data"]:
            lines.append(
                f"  Reloj: {time['errors_below_threshold']} fallos en {time['moves_below_threshold']} "
                "jugadas con poco tiempo"
            )
        moments = [m for m in analysis["moves"] if m["color"] == color and m["classification"] in allowed]
        lines.append("")
        lines.append(f"Momentos críticos ({len(moments)}):" if moments else "Sin momentos críticos.")
        for move in moments:
            lines.extend(_format_moment(move))
    return "\n".join(lines)
