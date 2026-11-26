from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .chrome import BrowserNotFoundError, RenderError, find_browser, measure_overflow, print_pdf
from .data import ReportData, ReportDataError, build_report_data
from .fmt import esc, long_date, parse_date
from .narrative import Narrative, NarrativeError, load_narrative, parse_narrative
from .pages import PageBuilder

__all__ = [
    "BrowserNotFoundError", "Narrative", "NarrativeError", "RenderError", "RenderResult", "ReportData",
    "ReportDataError", "build_report_data", "find_browser", "load_narrative", "parse_narrative", "render_report",
]

STYLE_PATH = Path(__file__).with_name("style.css")
FOOTER_RESERVE_PX = 62
PAGE_NAMES_FIXED = ("Portada", "Panorama", "Estilo de juego", "Lo rescatable")
OVERFLOW_SCRIPT = f"""
window.addEventListener('load', function () {{
  var bad = [];
  document.querySelectorAll('.page').forEach(function (page, index) {{
    var top = page.getBoundingClientRect().top, bottom = 0;
    Array.prototype.forEach.call(page.children, function (child) {{
      if (!child.classList.contains('foot')) bottom = Math.max(bottom, child.getBoundingClientRect().bottom - top);
    }});
    var over = Math.round(bottom - (page.clientHeight - {FOOTER_RESERVE_PX}));
    if (over > 0) bad.push((index + 1) + ':' + over);
  }});
  document.documentElement.setAttribute('data-overflow', bad.join(','));
}});
"""


@dataclass(frozen=True)
class RenderResult:
    pdf_path: Path
    page_names: list[str]
    overflow: dict[int, int]

    def overflow_messages(self) -> list[str]:
        return [
            f"La página {page} ({self.page_names[page - 1]}) se pasa por {pixels} px: acorta los textos de esa sección."
            for page, pixels in sorted(self.overflow.items())
        ]


def _footer_date(report_date: str) -> str:
    parsed = parse_date(report_date)
    return report_date if parsed is None else f"{parsed[2]:02d}/{parsed[1]:02d}/{parsed[0]}"


def build_html(data: ReportData, narrative: Narrative, report_date: str) -> tuple[str, list[str]]:
    builder = PageBuilder(data, narrative, report_date)
    pages = builder.all_pages()
    names = [*PAGE_NAMES_FIXED, *(f"Mejora {i + 1}" for i in range(len(narrative.improvements))),
             "Momentos más caros", "Aperturas y plan", "Advertencias"]
    total = len(pages)
    footer_label = f"{data.player} · Reporte de juego · {_footer_date(report_date)}"
    body = ""
    for number, page in enumerate(pages, 1):
        footer = f'<div class="foot"><span>{esc(footer_label)}</span><span>{number} / {total}</span></div>'
        body += page.replace("</section>", footer + "</section>", 1)
    css = STYLE_PATH.read_text(encoding="utf-8")
    document = (f'<!doctype html><html lang="es"><head><meta charset="utf-8">'
                f"<title>Reporte de juego — {esc(data.player)} — {esc(long_date(report_date))}</title>"
                f"<style>{css}</style></head><body>{body}<script>{OVERFLOW_SCRIPT}</script></body></html>")
    return document, names


def render_report(analyses: list[dict[str, Any]], narrative: Narrative, pdf_path: Path, report_date: str,
                  low_clock_seconds: float = 60.0) -> RenderResult:
    data = build_report_data(analyses, low_clock_seconds)
    document, names = build_html(data, narrative, report_date)
    with tempfile.TemporaryDirectory(prefix="chess_analyst_report_") as workdir:
        html_path = Path(workdir) / "reporte.html"
        html_path.write_text(document, encoding="utf-8")
        overflow = measure_overflow(html_path)
        print_pdf(html_path, pdf_path)
    return RenderResult(pdf_path=pdf_path, page_names=names, overflow=overflow)
