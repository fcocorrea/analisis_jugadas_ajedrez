from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ENV_VAR = "CHROME_PATH"
TIMEOUT_SECONDS = 120
_OVERFLOW = re.compile(r'data-overflow="([^"]*)"')

_WINDOWS_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
_MAC_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)
_LINUX_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge")


class BrowserNotFoundError(RuntimeError):
    pass


class RenderError(RuntimeError):
    pass


def find_browser() -> Path:
    explicit = os.environ.get(ENV_VAR)
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise BrowserNotFoundError(f"{ENV_VAR} apunta a un archivo inexistente: {path}")
        return path
    if sys.platform == "win32":
        candidates = [Path(c) for c in _WINDOWS_CANDIDATES]
    elif sys.platform == "darwin":
        candidates = [Path(c) for c in _MAC_CANDIDATES]
    else:
        candidates = [Path(found) for name in _LINUX_NAMES if (found := shutil.which(name))]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise BrowserNotFoundError(
        f"No se encontró Chrome ni Edge para generar el PDF. Instálalo o define {ENV_VAR} con la ruta del ejecutable."
    )


def _run(browser: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory(prefix="chess_analyst_chrome_") as profile:
        command = [str(browser), "--headless=new", "--disable-gpu", "--no-first-run",
                   f"--user-data-dir={profile}", *args]
        try:
            return subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=TIMEOUT_SECONDS, check=True)
        except subprocess.CalledProcessError as error:
            raise RenderError(f"El navegador falló (código {error.returncode}): {error.stderr[-400:]}") from error
        except subprocess.TimeoutExpired as error:
            raise RenderError(f"El navegador no respondió en {TIMEOUT_SECONDS} s") from error


def measure_overflow(html_path: Path) -> dict[int, int]:
    result = _run(find_browser(), ["--window-size=1000,1400", "--virtual-time-budget=4000",
                                   "--dump-dom", html_path.as_uri()])
    match = _OVERFLOW.search(result.stdout)
    if not match or not match.group(1):
        return {}
    pairs = (item.split(":") for item in match.group(1).split(",") if item)
    return {int(page): int(pixels) for page, pixels in pairs}


def print_pdf(html_path: Path, pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    scratch = (html_path.parent / "salida.pdf").resolve()
    _run(find_browser(), ["--no-pdf-header-footer", f"--print-to-pdf={scratch}", html_path.as_uri()])
    if not scratch.is_file() or scratch.stat().st_size == 0:
        raise RenderError("El navegador no generó el PDF")
    try:
        shutil.move(str(scratch), str(pdf_path))
    except PermissionError as error:
        raise RenderError(f"No se pudo escribir {pdf_path}: ciérralo si está abierto en un visor.") from error
