from __future__ import annotations

import html
import re

MONTH_ABBR = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
MONTH_NAMES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)
_DATE = re.compile(r"(\d{4})[.-](\d{2})[.-](\d{2})")


def num(value: float | None, decimals: int = 1) -> str:
    return "—" if value is None else f"{value:.{decimals}f}".replace(".", ",")


def esc(value: object) -> str:
    return html.escape(str(value))


def parse_date(raw: str | None) -> tuple[int, int, int] | None:
    match = _DATE.fullmatch(raw or "")
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    return (year, month, day) if 1 <= month <= 12 else None


def short_date(raw: str | None) -> str:
    parsed = parse_date(raw)
    return "s/f" if parsed is None else f"{parsed[2]} {MONTH_ABBR[parsed[1] - 1]}"


def long_date(raw: str | None) -> str:
    parsed = parse_date(raw)
    return "sin fecha" if parsed is None else f"{parsed[2]} de {MONTH_NAMES[parsed[1] - 1]} de {parsed[0]}"


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    return f"{count} {singular if count == 1 else plural_form or singular + 's'}"
