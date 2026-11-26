from __future__ import annotations

import argparse
import dataclasses
import datetime
import json
import sys
from pathlib import Path

import chess
import chess.engine

from . import __version__
from .analyzer import SCHEMA_VERSION, analyze_game, san_line
from .config import ANALYSIS_DIR, CONFIG_PATH, PGN_DIR, REPORTS_DIR, Config, EngineConfig, load_config
from .digest import render_digest
from .engine import EngineNotFoundError, build_limit, find_stockfish, open_engine
from .library import plan_import, rewrite_without_duplicates, write_new_games
from .pgn_io import collect_pgn_files, game_id, iter_games
from .report_pdf import (
    BrowserNotFoundError, NarrativeError, RenderError, ReportDataError, find_browser, load_narrative, parse_narrative,
    render_report,
)
from .report_pdf.boards import ExampleError
from .scoring import ERROR_CLASSES, MATE_SCORE, format_eval
from .stats import aggregate, collect_analysis_files, load_analyses


def _log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _is_cached(path: Path, cfg: Config) -> bool:
    if not path.exists():
        return False
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    engine = cached.get("engine", {})
    return (
        cached.get("schema_version") == SCHEMA_VERSION
        and engine.get("depth") == cfg.engine.depth
        and engine.get("movetime") == cfg.engine.movetime
        and cached.get("player", {}).get("name") == cfg.player
        and cached.get("thresholds") == dataclasses.asdict(cfg.thresholds)
    )


def _apply_overrides(cfg: Config, args: argparse.Namespace) -> Config:
    engine_updates: dict[str, object] = {}
    if args.depth is not None:
        engine_updates.update(depth=args.depth, movetime=None)
    if args.movetime is not None:
        engine_updates.update(movetime=args.movetime, depth=None)
    if args.threads is not None:
        engine_updates["threads"] = args.threads
    engine: EngineConfig = dataclasses.replace(cfg.engine, **engine_updates)
    player = getattr(args, "player", None) or cfg.player
    return dataclasses.replace(cfg, player=player, engine=engine)


def _add_engine_overrides(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--depth", type=int, help="Profundidad fija del motor.")
    parser.add_argument("--movetime", type=float, help="Segundos por posición (reemplaza depth).")
    parser.add_argument("--threads", type=int, help="Hilos del motor.")


def cmd_doctor(_: argparse.Namespace) -> int:
    cfg = load_config()
    print(f"chess_analyst {__version__} | python-chess {chess.__version__}")
    print(f"Config: {CONFIG_PATH} | jugador: {cfg.player}")
    try:
        binary = find_stockfish(cfg.engine.path)
    except EngineNotFoundError as error:
        print(f"Stockfish: NO ENCONTRADO\n  {error}")
        return 1
    with open_engine(cfg.engine) as engine:
        print(f"Stockfish: {engine.id.get('name')} en {binary}")
        board = chess.Board()
        info = engine.analyse(board, build_limit(cfg.engine))
        print(f"Prueba de análisis OK (posición inicial, prof. {info.get('depth')}).")
    try:
        print(f"Navegador para PDF: {find_browser()}")
    except BrowserNotFoundError as error:
        print(f"Navegador para PDF: NO ENCONTRADO (solo afecta a report-pdf)\n  {error}")
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    cfg = _apply_overrides(load_config(), args)
    inputs = args.pgn or [str(PGN_DIR)]
    pgn_files = collect_pgn_files(inputs)
    if not pgn_files:
        _log("No se encontraron archivos .pgn.")
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    limit = build_limit(cfg.engine)

    analyzed = skipped = failed = 0
    with open_engine(cfg.engine) as engine:
        for pgn_file in pgn_files:
            for game in iter_games(pgn_file):
                identifier = game_id(game)
                target = out_dir / f"{identifier}.json"
                if not args.force and _is_cached(target, cfg):
                    skipped += 1
                    print(f"CACHE {target}")
                    continue
                plies = sum(1 for _ in game.mainline_moves())
                _log(f"Analizando {identifier} ({plies} jugadas)...")
                try:
                    analysis = analyze_game(engine, game, cfg, limit, pgn_file)
                except chess.engine.EngineError as error:
                    failed += 1
                    _log(f"ERROR en {identifier}: {error}")
                    continue
                target.write_text(
                    json.dumps(analysis, ensure_ascii=False, indent=1), encoding="utf-8"
                )
                analyzed += 1
                print(f"OK {target}")

    _log(f"Listo: {analyzed} analizadas, {skipped} en caché, {failed} con error.")
    return 1 if failed else 0


def cmd_probe(args: argparse.Namespace) -> int:
    cfg = _apply_overrides(load_config(), args)
    board = chess.Board(args.fen)
    for san in args.moves.split():
        board.push_san(san)
    with open_engine(cfg.engine) as engine:
        infos = engine.analyse(board, build_limit(cfg.engine), multipv=args.multipv)
    side = "Blancas" if board.turn == chess.WHITE else "Negras"
    print(f"Posición: {board.fen()} | mueven {side}")
    for rank, info in enumerate(infos, start=1):
        score = info["score"].white()
        evaluation = format_eval(score.score(mate_score=MATE_SCORE), score.mate())
        line = " ".join(san_line(board, info["pv"], args.length))
        print(f"{rank}. [{evaluation}] {line}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    source = Path(args.pgn)
    if not source.is_file():
        _log(f"No existe: {source}")
        return 1
    dest = Path(args.dest)
    plan = plan_import(source, dest, ANALYSIS_DIR)
    for identifier in plan.new_ids:
        print(f"NUEVA {identifier}")
    for identifier, where in plan.duplicates:
        print(f"DUPLICADA {identifier} (ya está en {where})")
    _log(f"{source.name}: {len(plan.new_ids)} nuevas, {len(plan.duplicates)} duplicadas.")

    if args.dry_run:
        return 0
    if plan.in_place:
        if plan.duplicates and args.remove_duplicates:
            if plan.new_games:
                rewrite_without_duplicates(plan)
                _log(f"{source.name} reescrito sin duplicados ({len(plan.new_games)} partidas).")
            else:
                _log(f"{source.name} no contiene nada nuevo; se deja intacto (puedes borrarlo).")
        elif plan.duplicates:
            _log("El archivo ya está en pgn/. Usa --remove-duplicates para quitar las repetidas de ese archivo.")
        return 0
    target = write_new_games(plan, dest)
    if target:
        print(f"OK {target}")
    else:
        _log("No hay partidas nuevas: no se copió nada a pgn/.")
    return 0


def _default_pdf_path(narrative_path: Path, report_date: str) -> Path:
    suffix = ".narrative.json"
    if narrative_path.name.endswith(suffix):
        return narrative_path.with_name(narrative_path.name[: -len(suffix)] + ".pdf")
    candidate = REPORTS_DIR / f"reporte_{report_date}.pdf"
    counter = 2
    while candidate.exists():
        candidate = REPORTS_DIR / f"reporte_{report_date}_{counter}.pdf"
        counter += 1
    return candidate


def cmd_report_pdf(args: argparse.Namespace) -> int:
    cfg = load_config()
    narrative_path = Path(args.narrative)
    if args.narrative == "-":
        if not args.validate_only:
            raise ValueError("--narrative - (entrada estándar) solo se permite con --validate-only")
        try:
            narrative = parse_narrative(json.load(sys.stdin))
        except json.JSONDecodeError as error:
            raise NarrativeError([f"JSON inválido ({error})"]) from error
    else:
        narrative = load_narrative(narrative_path)
    if args.validate_only:
        print("OK narrativa válida")
        return 0
    paths = collect_analysis_files(args.analysis or [str(ANALYSIS_DIR)])
    analyses = load_analyses(paths)
    if not analyses:
        _log("No hay análisis (JSON). Ejecuta 'analyze' primero.")
        return 1
    report_date = args.date or datetime.date.today().isoformat()
    pdf_path = Path(args.out) if args.out else _default_pdf_path(narrative_path, report_date)
    result = render_report(analyses, narrative, pdf_path, report_date, cfg.low_clock_seconds)
    print(f"OK {result.pdf_path}")
    problems = result.overflow_messages()
    for message in problems:
        _log(f"ERROR de maquetación: {message}")
    return 1 if problems else 0


def _read_analysis(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_show(args: argparse.Namespace) -> int:
    for path in collect_analysis_files(args.analysis):
        analysis = _read_analysis(str(path))
        if "moves" not in analysis:
            continue
        print(render_digest(analysis, side=args.side, min_class=args.min_class))
        print("\n" + "-" * 72 + "\n")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = collect_analysis_files(args.analysis or [str(ANALYSIS_DIR)])
    analyses = load_analyses(paths)
    if not analyses:
        _log("No hay análisis (JSON) en las rutas indicadas. Ejecuta 'analyze' primero.")
        return 1
    result = aggregate(analyses, top_n=args.top, low_clock_seconds=cfg.low_clock_seconds)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"OK {args.out}")
    else:
        print(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chess_analyst", description="Análisis de partidas de ajedrez con Stockfish."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="Verifica Stockfish, python-chess y la configuración.")
    doctor.set_defaults(func=cmd_doctor)

    analyze = sub.add_parser("analyze", help="Analiza PGN(s) y guarda un JSON por partida.")
    analyze.add_argument("pgn", nargs="*", help="Archivos, carpetas o patrones (por defecto: pgn/).")
    analyze.add_argument("--out", default=str(ANALYSIS_DIR), help="Carpeta de salida.")
    analyze.add_argument("--player", help="Nombre de usuario a analizar (por defecto: config.json).")
    _add_engine_overrides(analyze)
    analyze.add_argument("--force", action="store_true", help="Reanaliza aunque exista caché.")
    analyze.set_defaults(func=cmd_analyze)

    probe = sub.add_parser("probe", help="Consulta al motor las mejores líneas de una posición.")
    probe.add_argument("fen", help="FEN de la posición (entre comillas).")
    probe.add_argument("--moves", default="", help="Jugadas SAN a aplicar antes, separadas por espacio.")
    probe.add_argument("--multipv", type=int, default=3, help="Cantidad de líneas candidatas.")
    probe.add_argument("--length", type=int, default=8, help="Jugadas por línea.")
    _add_engine_overrides(probe)
    probe.set_defaults(func=cmd_probe)

    show = sub.add_parser("show", help="Resumen legible de partidas ya analizadas.")
    show.add_argument("analysis", nargs="+", help="JSON(s) o carpeta de análisis.")
    show.add_argument("--side", choices=("player", "opponent", "both"), default="player")
    show.add_argument("--min-class", choices=ERROR_CLASSES, default="inaccuracy")
    show.set_defaults(func=cmd_show)

    import_cmd = sub.add_parser("import", help="Agrega un PGN nuevo a pgn/ omitiendo partidas ya existentes.")
    import_cmd.add_argument("pgn", help="PGN nuevo (dentro o fuera de pgn/).")
    import_cmd.add_argument("--dest", default=str(PGN_DIR), help="Carpeta de partidas (por defecto: pgn/).")
    import_cmd.add_argument("--dry-run", action="store_true", help="Solo informa, no escribe nada.")
    import_cmd.add_argument("--remove-duplicates", action="store_true",
                            help="Si el PGN ya está en pgn/, reescribe ese archivo sin las partidas repetidas.")
    import_cmd.set_defaults(func=cmd_import)

    report = sub.add_parser("report-pdf", help="Genera el reporte PDF (gráficos + narrativa del entrenador).")
    report.add_argument("analysis", nargs="*", help="JSON(s) o carpeta de análisis (por defecto: analysis/).")
    report.add_argument("--narrative", required=True,
                        help="JSON con la narrativa (ver skill chess-report); '-' lee stdin solo con --validate-only.")
    report.add_argument("--out", help="Ruta del PDF (por defecto junto a la narrativa).")
    report.add_argument("--date", help="Fecha del reporte AAAA-MM-DD (por defecto: hoy).")
    report.add_argument("--validate-only", action="store_true", help="Solo valida la narrativa.")
    report.set_defaults(func=cmd_report_pdf)

    stats = sub.add_parser("stats", help="Estadísticas agregadas del jugador (JSON).")
    stats.add_argument("analysis", nargs="*", help="JSON(s) o carpeta (por defecto: analysis/).")
    stats.add_argument("--top", type=int, default=10, help="Cantidad de momentos críticos.")
    stats.add_argument("--out", help="Guardar el JSON en este archivo en vez de imprimirlo.")
    stats.set_defaults(func=cmd_stats)

    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (EngineNotFoundError, FileNotFoundError, ValueError, BrowserNotFoundError, RenderError,
            NarrativeError, ReportDataError, ExampleError) as error:
        _log(f"ERROR: {error}")
        return 1
