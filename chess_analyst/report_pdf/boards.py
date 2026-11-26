from __future__ import annotations

import base64
from typing import Any

import chess
import chess.svg

from .fmt import esc, num

PLAYED_ARROW = "#ec4647e0"
BEST_ARROW = "#0aac23e0"
BOARD_COLORS = {"square light": "#eef2f8", "square dark": "#8aa4c8", "margin": "#ffffff", "coord": "#444444"}


class ExampleError(ValueError):
    pass


def board_image(analysis: dict[str, Any], move: dict[str, Any], size: int = 290) -> str:
    if "best_uci" not in move:
        raise ExampleError(
            f"{analysis['game_id']}: la jugada {move['move_number']} no tiene mejor alternativa "
            "(fue la del motor o casi); elige una imprecisión, error o error grave."
        )
    board = chess.Board(move["fen_before"])
    played = chess.Move.from_uci(move["uci"])
    best = chess.Move.from_uci(move["best_uci"])
    orientation = chess.WHITE if analysis["player"]["color"] == "white" else chess.BLACK
    svg = chess.svg.board(
        board, size=size, orientation=orientation, coordinates=True,
        arrows=[chess.svg.Arrow(played.from_square, played.to_square, color=PLAYED_ARROW),
                chess.svg.Arrow(best.from_square, best.to_square, color=BEST_ARROW)],
        colors=BOARD_COLORS,
    )
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="board" src="data:image/svg+xml;base64,{data}" alt="Tablero de la jugada"/>'


def board_card(analysis: dict[str, Any], move: dict[str, Any], title: str, text: str) -> str:
    dots = "." if move["color"] == "white" else "..."
    before = move["eval_before"].replace(".", ",")
    after = move["eval_after"].replace(".", ",")
    chip = f"Evaluación (blancas) {before} → {after} · caída {num(move['win_loss'])} puntos"
    return f"""
    <div class="board-card">
      <div class="bc-title">{esc(title)}</div>
      {board_image(analysis, move)}
      <div class="bc-legend"><span class="arrow red"></span>Jugaste <b>{move['move_number']}{dots}{esc(move['san'])}</b>
        <span class="arrow green"></span>Mejor <b>{esc(move['best_san'])}</b></div>
      <div class="bc-chip">{esc(chip)}</div>
      <p class="bc-text">{esc(text)}</p>
    </div>"""
