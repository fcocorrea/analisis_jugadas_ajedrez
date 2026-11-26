from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .fmt import esc, num, short_date

BLUE, ORANGE, VIOLET, AQUA, RED = "#257de0", "#f47230", "#6a4ce2", "#00b894", "#ec4647"
NAVY = "#0e3d7e"
INK, INK2, GRID, BASE, NEUTRAL = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#b9bec6"

WIDE = 673
HALF = 330


def _open(width: int, height: int) -> str:
    return f'<svg class="chart" viewBox="0 0 {width} {height}" width="100%" role="img">'


def _bar_right(x: float, y: float, w: float, h: float, color: str, r: float = 4) -> str:
    if w <= 0:
        return ""
    r = min(r, w, h / 2)
    d = (f"M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} "
         f"a{r},{r} 0 0 1 {-r},{r} h{-(w - r):.1f} z")
    return f'<path d="{d}" fill="{color}"/>'


def _bar_left(x_right: float, y: float, w: float, h: float, color: str, r: float = 4) -> str:
    if w <= 0:
        return ""
    r = min(r, w, h / 2)
    d = (f"M{x_right:.1f},{y:.1f} h{-(w - r):.1f} a{r},{r} 0 0 0 {-r},{r} v{h - 2 * r:.1f} "
         f"a{r},{r} 0 0 0 {r},{r} h{w - r:.1f} z")
    return f'<path d="{d}" fill="{color}"/>'


def _bar_up(x: float, y_base: float, w: float, h: float, color: str, r: float = 4) -> str:
    if h <= 0:
        return ""
    r = min(r, w / 2, h)
    d = (f"M{x:.1f},{y_base:.1f} v{-(h - r):.1f} a{r},{r} 0 0 1 {r},{-r} h{w - 2 * r:.1f} "
         f"a{r},{r} 0 0 1 {r},{r} v{h - r:.1f} z")
    return f'<path d="{d}" fill="{color}"/>'


def hbar_chart(rows: Sequence[dict[str, Any]], width: int = HALF, label_w: int = 92,
               max_v: float | None = None) -> str:
    if not rows:
        return ""
    row_h, bar_h, top = 30, 15, 6
    height = top + row_h * len(rows) + 4
    max_v = max_v or max(max(r["value"] for r in rows) * 1.18, 1)
    plot_w = width - label_w - 44
    step = 5 if max_v <= 30 else 10
    parts = [_open(width, height)]
    for tick in range(0, int(max_v) + 1, step):
        x = label_w + tick / max_v * plot_w
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 2}" y2="{height - 4}" stroke="{GRID}"/>')
    for i, row in enumerate(rows):
        y = top + i * row_h + (row_h - bar_h) / 2
        w = row["value"] / max_v * plot_w
        weight = "700" if row.get("bold") else "400"
        parts.append(f'<text x="0" y="{y + bar_h - 3:.1f}" font-size="11" fill="{INK}" font-weight="{weight}">{esc(row["label"])}</text>')
        parts.append(_bar_right(label_w, y, w, bar_h, row["color"]))
        parts.append(f'<text x="{label_w + w + 6:.1f}" y="{y + bar_h - 3:.1f}" font-size="11.5" font-weight="700" fill="{INK}">{num(row["value"])}</text>')
    parts.append(f'<line x1="{label_w}" x2="{label_w}" y1="{top - 2}" y2="{height - 4}" stroke="{BASE}"/>')
    parts.append("</svg>")
    return "".join(parts)


def grouped_columns(categories: Sequence[str], series: Sequence[dict[str, Any]], width: int = HALF,
                    height: int = 200, max_v: float | None = None) -> str:
    if not categories or not series:
        return ""
    peak = max(max(s["values"]) for s in series)
    max_v = max_v or max(5.0, (int(peak / 5) + 1) * 5)
    left, right, top, bottom = 28, 6, 22, 34
    plot_w, plot_h = width - left - right, height - top - bottom
    group_w = plot_w / len(categories)
    bar_w = min(30, (group_w - 14) / len(series) - 5)
    gap = 5
    y0 = top + plot_h
    parts = [_open(width, height)]
    for tick in range(0, int(max_v) + 1, 5):
        y = y0 - tick / max_v * plot_h
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/>')
        parts.append(f'<text x="{left - 6}" y="{y + 3.5:.1f}" font-size="9.5" fill="{INK2}" text-anchor="end">{tick}</text>')
    parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y0}" y2="{y0}" stroke="{BASE}"/>')
    for ci, category in enumerate(categories):
        cx = left + group_w * ci + group_w / 2
        total_w = len(series) * bar_w + (len(series) - 1) * gap
        for si, s in enumerate(series):
            value = s["values"][ci]
            x = cx - total_w / 2 + si * (bar_w + gap)
            h = value / max_v * plot_h
            parts.append(_bar_up(x, y0, bar_w, h, s["color"]))
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y0 - h - 5:.1f}" font-size="11" font-weight="700" fill="{INK}" text-anchor="middle">{num(value)}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{y0 + 16}" font-size="11" fill="{INK}" text-anchor="middle">{esc(category)}</text>')
    if len(series) > 1:
        lx = left
        for s in series:
            parts.append(f'<rect x="{lx}" y="3" width="10" height="10" rx="2" fill="{s["color"]}"/>')
            parts.append(f'<text x="{lx + 15}" y="12" font-size="10.5" fill="{INK2}">{esc(s["name"])}</text>')
            lx += 15 + len(s["name"]) * 6.2 + 16
    parts.append("</svg>")
    return "".join(parts)


def diverging_chart(rows: Sequence[tuple[str, int, int]], width: int = HALF) -> str:
    if not rows:
        return ""
    label_w, row_h, bar_h, top = 84, 32, 15, 24
    height = top + row_h * len(rows) + 4
    cx = label_w + (width - label_w) / 2
    half = (width - label_w) / 2 - 24
    max_v = max(max(wins, losses) for _, wins, losses in rows) or 1
    parts = [_open(width, height)]
    parts.append(f'<text x="{cx - 8:.1f}" y="12" font-size="10.5" fill="{INK2}" text-anchor="end">Derrotas</text>')
    parts.append(f'<text x="{cx + 8:.1f}" y="12" font-size="10.5" fill="{INK2}">Victorias</text>')
    for i, (label, wins, losses) in enumerate(rows):
        y = top + i * row_h + (row_h - bar_h) / 2
        win_w, loss_w = wins / max_v * half, losses / max_v * half
        parts.append(f'<text x="0" y="{y + bar_h - 3:.1f}" font-size="11" fill="{INK}">{esc(label)}</text>')
        parts.append(_bar_right(cx + 1.5, y, win_w, bar_h, BLUE))
        parts.append(_bar_left(cx - 1.5, y, loss_w, bar_h, RED))
        parts.append(f'<text x="{cx + 1.5 + win_w + 6:.1f}" y="{y + bar_h - 3:.1f}" font-size="11.5" font-weight="700" fill="{INK}">{wins}</text>')
        parts.append(f'<text x="{cx - 1.5 - loss_w - 6:.1f}" y="{y + bar_h - 3:.1f}" font-size="11.5" font-weight="700" fill="{INK}" text-anchor="end">{losses}</text>')
    parts.append(f'<line x1="{cx}" x2="{cx}" y1="{top - 4}" y2="{height - 2}" stroke="{BASE}"/>')
    parts.append("</svg>")
    return "".join(parts)


def trend_chart(games: Sequence[dict[str, Any]], width: int = WIDE, height: int = 215,
                window: int = 7) -> str:
    if not games:
        return ""
    left, right, top, bottom = 34, 8, 26, 34
    plot_w, plot_h = width - left - right, height - top - bottom
    n = len(games)
    accuracies = [g["accuracy"] for g in games]
    ymin = max(0, int(min(accuracies) // 10 * 10 - 10))
    ymax = 100
    sx = lambda i: left + (i + 0.5) * plot_w / n
    sy = lambda v: top + plot_h - (v - ymin) / (ymax - ymin) * plot_h
    parts = [_open(width, height)]
    for tick in range(ymin, ymax + 1, 10):
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{sy(tick):.1f}" y2="{sy(tick):.1f}" stroke="{GRID}"/>')
        parts.append(f'<text x="{left - 6}" y="{sy(tick) + 3.5:.1f}" font-size="9.5" fill="{INK2}" text-anchor="end">{tick}</text>')
    parts.append(f'<line x1="{left}" x2="{width - right}" y1="{top + plot_h}" y2="{top + plot_h}" stroke="{BASE}"/>')

    days: list[list[Any]] = []
    for i, game in enumerate(games):
        if not days or days[-1][0] != game["date"]:
            days.append([game["date"], i, i])
        else:
            days[-1][2] = i
    for k, (date, first, last) in enumerate(days):
        if k > 0:
            xs = left + first * plot_w / n
            parts.append(f'<line x1="{xs:.1f}" x2="{xs:.1f}" y1="{top - 6}" y2="{top + plot_h + 6}" stroke="{BASE}" stroke-dasharray="2 3"/>')
        parts.append(f'<text x="{(sx(first) + sx(last)) / 2:.1f}" y="{top + plot_h + 18}" font-size="10" fill="{INK2}" text-anchor="middle">{short_date(date)}</text>')

    points = []
    for i in range(n):
        lo = max(0, i - window + 1)
        points.append((sx(i), sy(sum(accuracies[lo:i + 1]) / (i + 1 - lo))))
    parts.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" points="%s"/>'
                 % (NAVY, " ".join(f"{x:.1f},{y:.1f}" for x, y in points)))
    for i, game in enumerate(games):
        x, y = sx(i), sy(game["accuracy"])
        if game["result"] == "win":
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="{BLUE}" stroke="#fff" stroke-width="1.5"/>')
        elif game["result"] == "loss":
            parts.append(f'<path d="M{x - 3.6:.1f},{y - 3.6:.1f} l7.2,7.2 M{x + 3.6:.1f},{y - 3.6:.1f} l-7.2,7.2" stroke="{RED}" stroke-width="2.2" stroke-linecap="round"/>')
        else:
            parts.append(f'<path d="M{x:.1f},{y - 5:.1f} l5,5 l-5,5 l-5,-5 z" fill="{NEUTRAL}" stroke="{INK2}"/>')
    lx = left
    for kind, color, text in (("circle", BLUE, "Victoria"), ("x", RED, "Derrota"),
                              ("diamond", NEUTRAL, "Tablas"), ("line", NAVY, f"Media móvil ({window} partidas)")):
        if kind == "circle":
            parts.append(f'<circle cx="{lx + 5}" cy="8" r="4.2" fill="{color}"/>')
        elif kind == "x":
            parts.append(f'<path d="M{lx + 1.4},4.4 l7.2,7.2 M{lx + 8.6},4.4 l-7.2,7.2" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
        elif kind == "diamond":
            parts.append(f'<path d="M{lx + 5},3 l5,5 l-5,5 l-5,-5 z" fill="{color}" stroke="{INK2}"/>')
        else:
            parts.append(f'<line x1="{lx}" x2="{lx + 12}" y1="8" y2="8" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<text x="{lx + 17}" y="12" font-size="10.5" fill="{INK2}">{text}</text>')
        lx += 17 + len(text) * 5.9 + 18
    parts.append("</svg>")
    return "".join(parts)


def curve_panel(points: Sequence[tuple[int, float]], mark_ply: int | None = None, width: int = 215,
                height: int = 96, color: str = BLUE) -> str:
    left, right, top, bottom = 24, 6, 8, 20
    last = max(points[-1][0], 1)
    plot_w, plot_h = width - left - right, height - top - bottom
    sx = lambda p: left + p / last * plot_w
    sy = lambda v: top + plot_h - v / 100 * plot_h
    values = dict(points)
    parts = [_open(width, height)]
    for tick in (0, 50, 100):
        dash = "" if tick == 0 else ' stroke-dasharray="2 3"'
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{sy(tick):.1f}" y2="{sy(tick):.1f}" stroke="{BASE if tick == 0 else GRID}"{dash}/>')
        parts.append(f'<text x="{left - 5}" y="{sy(tick) + 3.5:.1f}" font-size="9" fill="{INK2}" text-anchor="end">{tick}</text>')
    line = " ".join(f"{sx(p):.1f},{sy(v):.1f}" for p, v in points)
    parts.append(f'<polygon points="{left},{sy(0):.1f} {line} {sx(last):.1f},{sy(0):.1f}" fill="{color}" opacity="0.14"/>')
    parts.append(f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/>')
    if mark_ply is not None and mark_ply in values and mark_ply - 1 in values:
        parts.append(f'<line x1="{sx(mark_ply):.1f}" x2="{sx(mark_ply):.1f}" y1="{top}" y2="{sy(0):.1f}" stroke="{RED}" stroke-width="1.2" stroke-dasharray="3 2"/>')
        parts.append(f'<circle cx="{sx(mark_ply - 1):.1f}" cy="{sy(values[mark_ply - 1]):.1f}" r="3.6" fill="#fff" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<circle cx="{sx(mark_ply):.1f}" cy="{sy(values[mark_ply]):.1f}" r="4" fill="{RED}" stroke="#fff" stroke-width="1.5"/>')
    parts.append(f'<text x="{left}" y="{height - 5}" font-size="9.5" fill="{INK2}">jugada 0</text>')
    parts.append(f'<text x="{width - right}" y="{height - 5}" font-size="9.5" fill="{INK2}" text-anchor="end">{(last + 1) // 2}</text>')
    parts.append("</svg>")
    return "".join(parts)


def outcome_bar(wins: int, draws: int, losses: int, width: int = WIDE) -> str:
    total = wins + draws + losses
    if total == 0:
        return ""
    height, bar_h, top = 46, 22, 4
    parts = [_open(width, height)]
    x = 0.0
    for count, color, label in ((wins, BLUE, "Ganaste"), (draws, NEUTRAL, "Tablas"), (losses, RED, "No ganaste")):
        if count == 0:
            continue
        w = count / total * width
        parts.append(f'<rect x="{x + 1:.1f}" y="{top}" width="{max(w - 2, 0):.1f}" height="{bar_h}" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{x + w / 2:.1f}" y="{top + bar_h / 2 + 4.5}" font-size="12.5" font-weight="700" fill="#fff" text-anchor="middle">{count}</text>')
        parts.append(f'<text x="{x + w / 2:.1f}" y="{top + bar_h + 15}" font-size="10.5" fill="{INK2}" text-anchor="middle">{label}</text>')
        x += w
    parts.append("</svg>")
    return "".join(parts)
