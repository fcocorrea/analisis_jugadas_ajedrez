from __future__ import annotations

from typing import Any

from . import charts
from .boards import ExampleError, board_card
from .charts import AQUA, BLUE, NAVY, NEUTRAL, ORANGE, RED, VIOLET, WIDE
from .data import ADVANTAGE_PERCENT, HEATMAP_MIN_MOVES, HIGH_WIN_PERCENT, Group, ReportData, opponent_header, player_curve
from .fmt import esc, long_date, num, plural, short_date
from .narrative import Advisory, Narrative

PHASES = (("opening", "Apertura"), ("middlegame", "Medio juego"), ("endgame", "Final"))
STATES = (("advantage", "Con ventaja"), ("equal", "Igualada"), ("disadvantage", "Con desventaja"))
PIECE_NAMES = {"bishop": "Alfil", "knight": "Caballo", "pawn": "Peón", "rook": "Torre", "queen": "Dama", "king": "Rey"}
RESULT_WORDS = {"win": "victoria", "loss": "derrota", "draw": "tablas"}
HEAT_STEPS = ((0, "#eef4fd", "#191919"), (5, "#cce3fd", "#191919"), (10, "#9dc8f7", "#191919"),
              (15, "#519ced", "#ffffff"), (20, "#2370cd", "#ffffff"), (25, "#0f4a96", "#ffffff"))
MARKS = {"inaccuracy": "?!", "mistake": "?", "blunder": "??"}
DEFAULT_DEPTH = 18


class PageBuilder:
    def __init__(self, data: ReportData, narrative: Narrative, report_date: str) -> None:
        self.d = data
        self.n = narrative
        self.report_date = report_date

    # ------------------------------------------------------------ helpers
    def _severe(self, stats: dict[str, Any]) -> float | None:
        return stats["overall"]["severe_errors_per_100_moves"]

    def _opponent(self, analysis: dict[str, Any]) -> str:
        return opponent_header(analysis, "") or "rival"

    def _game_label(self, analysis: dict[str, Any]) -> str:
        date = analysis["headers"].get("UTCDate") or analysis["headers"].get("Date")
        return f"vs. {self._opponent(analysis)} · {short_date(date)}"

    def _find_game(self, fragment: str) -> dict[str, Any]:
        matches = [a for a in self.d.games if fragment in a["game_id"]]
        if len(matches) != 1:
            raise ExampleError(f"Ejemplo '{fragment}': {len(matches)} partidas coinciden (debe ser exactamente 1).")
        return matches[0]

    def _scope_rows(self) -> list[tuple[str, dict[str, Any]]]:
        s = self.d.stats
        rows: list[tuple[str, dict[str, Any]]] = [("Total", s), ("Blancas", s["by_color"]["white"]), ("Negras", s["by_color"]["black"])]
        rows = [r for r in rows if r[0] == "Total" or r[1]["games"]]
        if self.d.bots and self.d.humans:
            rows += [("Contra bots", self.d.bots.stats), ("Contra humanos", self.d.humans.stats)]
        rows += [(g.label, g.stats) for g in self.d.time_groups]
        return rows

    @staticmethod
    def _scope_values(stats: dict[str, Any]) -> tuple[int, str, float | None, float | None, float | None]:
        games = stats.get("games_analyzed", stats.get("games"))
        overall = stats["overall"] if "overall" in stats else stats
        record = stats["record"]
        return (games, f"{record['wins']}-{record['draws']}-{record['losses']}", stats["score_percent"],
                overall["accuracy"], overall["severe_errors_per_100_moves"])

    # ------------------------------------------------------------ pages
    def cover(self) -> str:
        d, s, n = self.d, self.d.stats, self.n
        overall = s["overall"]
        depth = f"profundidad {next(iter(d.depths))}" if len(d.depths) == 1 else "profundidad variable"
        site = f" de {' y '.join(sorted(d.sites))}" if d.sites else ""
        period = f", del {short_date(d.first_date)} al {short_date(d.last_date)}" if d.first_date else ""
        time_losses = next((losses for name, _, losses in d.terminations if name == "Tiempo"), 0)
        time_wins = next((wins for name, wins, _ in d.terminations if name == "Tiempo"), 0)
        if time_losses:
            fourth = (time_losses, "Derrotas por tiempo",
                      "y ninguna victoria por tiempo" if not time_wins else f"y {plural(time_wins, 'victoria')} por tiempo")
        else:
            fourth = (len(s["saved_games"]), "Partidas salvadas", "estabas casi perdido (≤ 20 %) y no perdiste")
        composition = "".join(
            f"<tr><td>{esc(g.label)}</td><td class='r'>{len(g.analyses)}</td><td>{esc(g.colors)}</td>"
            f"<td class='r'>{esc(g.own_elo or '—')}</td><td class='r'>{esc(g.opponent_elo or '—')}</td></tr>"
            for g in d.composition
        )
        scope_note = f"<p class='note'>{esc(n.scope_note)}</p>" if n.scope_note else ""
        return f"""
<section class="page cover">
  <div class="hero">
    <div class="hero-board"></div>
    <div class="eyebrow">Reporte de juego · {esc(long_date(self.report_date))}</div>
    <h1>{esc(d.player)}</h1>
    <p class="lead">{plural(len(d.games), 'partida')}{esc(site)} analizadas con {esc(d.engine_name)} ({depth}){esc(period)}.
    Qué haces bien, dónde se te escapan los puntos y cómo trabajarlo.</p>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="kpi-v">{num(s['score_percent'])}<small> %</small></div><div class="kpi-l">Puntaje</div><div class="kpi-s">{plural(s['record']['wins'], 'victoria')} · {plural(s['record']['draws'], 'tabla')} · {plural(s['record']['losses'], 'derrota')}</div></div>
    <div class="kpi"><div class="kpi-v">{num(overall['severe_errors_per_100_moves'])}</div><div class="kpi-l">Errores graves por 100 jugadas</div><div class="kpi-s">{overall['mistakes']} errores y {overall['blunders']} errores graves en {overall['moves']} jugadas</div></div>
    <div class="kpi accent"><div class="kpi-v">{len(s['blown_wins'])}</div><div class="kpi-l">Partidas ganadas que se escaparon</div><div class="kpi-s">llegaste a ≥ {HIGH_WIN_PERCENT:.0f} % de probabilidad de ganar</div></div>
    <div class="kpi accent"><div class="kpi-v">{fourth[0]}</div><div class="kpi-l">{fourth[1]}</div><div class="kpi-s">{fourth[2]}</div></div>
  </div>
  <h2 class="section">Resumen ejecutivo</h2>
  <div class="cards3">
    {self._summary_card('good', '✓', 'Fortaleza', n.strength)}
    {self._summary_card('bad', '!', 'Debilidad', n.weakness)}
    {self._summary_card('focus', '→', 'Prioridad', n.priority)}
  </div>
  <h2 class="section">Composición de la muestra</h2>
  <table class="tbl">
    <thead><tr><th>Grupo</th><th class="r">Partidas</th><th>Color del alumno</th><th class="r">Tu Elo en el header</th><th class="r">Elo rival</th></tr></thead>
    <tbody>{composition}</tbody>
  </table>
  {scope_note}
  <h2 class="section">Cómo leer este reporte</h2>
  <div class="glossary">
    <div><b>Probabilidad de ganar</b><span>Evaluación de Stockfish convertida a porcentaje, vista desde quien mueve.</span></div>
    <div><b>Error grave</b><span>Baja tu probabilidad de ganar 10 puntos o más. "Errores graves / 100" suma errores y errores graves.</span></div>
    <div><b>Precisión</b><span>Nota de 0 a 100 por jugada; la de la partida es el promedio.</span></div>
    <div><b>Ventaja decisiva</b><span>Posición con {HIGH_WIN_PERCENT:.0f} % o más de probabilidad de ganar.</span></div>
  </div>
</section>"""

    @staticmethod
    def _summary_card(kind: str, icon: str, tag: str, card: Any) -> str:
        return (f'<div class="card {kind}"><div class="card-tag"><span class="ico">{icon}</span>{tag}</div>'
                f"<h3>{esc(card.title)}</h3><p>{esc(card.text)}</p></div>")

    def overview(self) -> str:
        d, s = self.d, self.d.stats
        by_color = s["by_color"]
        error_rows = [dict(label="Total", value=self._severe(s) or 0, color=NAVY, bold=True)]
        if by_color["white"]["games"]:
            error_rows.append(dict(label="Blancas", value=by_color["white"]["severe_errors_per_100_moves"] or 0, color=BLUE))
        if by_color["black"]["games"]:
            error_rows.append(dict(label="Negras", value=by_color["black"]["severe_errors_per_100_moves"] or 0, color=ORANGE))
        if d.bots and d.humans:
            error_rows += [dict(label="Humanos", value=self._severe(d.humans.stats) or 0, color=VIOLET),
                           dict(label="Bots", value=self._severe(d.bots.stats) or 0, color=AQUA)]
        if d.terminations:
            time_row = next((row for row in d.terminations if row[0] == "Tiempo"), None)
            callout = ""
            if time_row and time_row[2]:
                callout = (f"<p class='callout-s'><b>Tiempo:</b> {plural(time_row[1], 'victoria')} y "
                           f"{plural(time_row[2], 'derrota')}.</p>")
            right = (f"<h3 class='ct'>Cómo terminaron tus partidas</h3><p class='sub'>según el header Termination</p>"
                     f"{charts.diverging_chart(d.terminations)}{callout}")
        else:
            right = ("<h3 class='ct'>Cómo terminaron tus partidas</h3>"
                     "<p class='callout-s'>El PGN no trae el motivo de finalización (header Termination).</p>")
        trend_note = ""
        if d.n_days < 10:
            trend_note = (f"<p class='note'>{plural(d.n_days, 'día')} no alcanzan para hablar de tendencia: "
                          "la media móvil sube y baja sin una dirección clara.</p>")
        accuracy_note = ""
        if (s["overall"]["accuracy"] or 0) >= 85:
            accuracy_note = (f"<p class='note'>{num(s['overall']['accuracy'])} de precisión parece alto, pero en partidas cortas "
                             "con muchas jugadas obvias la media sube sola. Para medirte, mira los errores graves por 100 jugadas.</p>")
        table = "".join(
            f"<tr><td>{esc(name)}</td><td class='r'>{v[0]}</td><td class='r'>{v[1]}</td><td class='r'>{num(v[2])} %</td>"
            f"<td class='r'>{num(v[3])}</td><td class='r b'>{num(v[4])}</td></tr>"
            for name, stats in self._scope_rows() for v in [self._scope_values(stats)]
        )
        return f"""
<section class="page">
  <h2 class="section first">Panorama general</h2>
  <div class="two">
    <div class="panel"><h3 class="ct">Errores graves por 100 jugadas</h3><p class="sub">error + error grave, por ámbito</p>
      {charts.hbar_chart(error_rows, max_v=max(20, max(r['value'] for r in error_rows) * 1.25))}
    </div>
    <div class="panel">{right}</div>
  </div>
  <div class="panel wide"><h3 class="ct">Precisión por partida</h3><p class="sub">las {len(d.games)} partidas en orden de fecha; cada marca es una partida (precisión 0–100)</p>
    {charts.trend_chart(s['games'])}{trend_note}
  </div>
  <h3 class="ct tbl-h">Resultados por ámbito</h3>
  <table class="tbl compact">
    <thead><tr><th>Ámbito</th><th class="r">Partidas</th><th class="r">V-T-D</th><th class="r">Puntaje</th><th class="r">Precisión</th><th class="r">Errores graves / 100</th></tr></thead>
    <tbody>{table}</tbody>
  </table>
  {accuracy_note}
</section>"""

    def _heatmap(self) -> str:
        head = "".join(f"<div class='hm-h'>{label}</div>" for _, label in PHASES)
        out = f"<div class='hm'><div></div>{head}"
        for state, label in STATES:
            out += f"<div class='hm-r'>{label}</div>"
            for phase, _ in PHASES:
                total, severe = self.d.heatmap.get((state, phase), (0, 0))
                rate = 100 * severe / total if total else 0.0
                background, foreground = next((b, f) for t, b, f in reversed(HEAT_STEPS) if rate >= t)
                low = total < HEATMAP_MIN_MOVES
                note = "<i>poca muestra</i>" if low else ""
                out += (f"<div class='hm-c{' low' if low else ''}' style='background:{background};color:{foreground}'>"
                        f"<b>{num(rate) if total else '—'}</b><span>{severe} de {total} jugadas</span>{note}</div>")
        return out + "</div>"

    def _heat_reading(self) -> str:
        eligible = [(100 * severe / total, state, phase, total) for (state, phase), (total, severe) in self.d.heatmap.items()
                    if total >= HEATMAP_MIN_MOVES]
        hot = sorted(eligible, reverse=True)[:2]
        if not hot:
            return "Ninguna casilla alcanza 40 jugadas: se leen solo como indicio."
        state_names, phase_names = dict(STATES), dict(PHASES)
        focus = " y ".join(f"{state_names[s].lower()} en {phase_names[p].lower()} ({num(rate)})" for rate, s, p, _ in hot)
        return (f"Con muestra suficiente, los focos son {focus}. "
                f"Las casillas con menos de {HEATMAP_MIN_MOVES} jugadas se leen solo como indicio.")

    def style(self) -> str:
        d, s, n = self.d, self.d.stats, self.n
        categories = [label for _, label in PHASES]
        if d.bots and d.humans:
            series = [
                dict(name="Humanos", color=VIOLET, values=[d.humans.stats["by_phase"][k]["severe_errors_per_100_moves"] or 0 for k, _ in PHASES]),
                dict(name="Bots", color=AQUA, values=[d.bots.stats["by_phase"][k]["severe_errors_per_100_moves"] or 0 for k, _ in PHASES]),
            ]
            phase_sub = "por 100 jugadas, humanos vs. bots"
        else:
            series = [dict(name="Todas", color=BLUE, values=[s["by_phase"][k]["severe_errors_per_100_moves"] or 0 for k, _ in PHASES])]
            phase_sub = "por 100 jugadas"
        state_values = {k: s["by_position_state"][k]["severe_errors_per_100_moves"] or 0 for k, _ in STATES}
        top_state = max(state_values, key=state_values.get)
        state_rows = [dict(label=label, value=state_values[k], color=BLUE if k == top_state else NEUTRAL, bold=k == top_state)
                      for k, label in STATES]
        pieces = sorted(s["by_piece_moved"].items(), key=lambda kv: kv[1]["severe_errors_per_100_moves"] or 0, reverse=True)
        piece_rows = [dict(label=PIECE_NAMES.get(k, k), value=v["severe_errors_per_100_moves"] or 0,
                           color=BLUE if i < 2 else NEUTRAL, bold=i < 2) for i, (k, v) in enumerate(pieces)]
        ceiling = max(20, max(state_values.values()) * 1.3)
        phase_note = f"<p class='callout-s'>{esc(n.phase_note)}</p>" if n.phase_note else ""
        state_note = f"<p class='callout-s'>{esc(n.state_note)}</p>" if n.state_note else ""
        notes = "".join(f"<li>{esc(note)}</li>" for note in n.style_notes)
        return f"""
<section class="page">
  <h2 class="section first">Estilo de juego</h2>
  <div class="two">
    <div class="panel"><h3 class="ct">Errores graves por fase</h3><p class="sub">{phase_sub}</p>{charts.grouped_columns(categories, series, max_v=ceiling)}{phase_note}</div>
    <div class="panel"><h3 class="ct">Según el estado de la posición</h3><p class="sub">errores graves por 100 jugadas</p>{charts.hbar_chart(state_rows, max_v=ceiling, label_w=96)}{state_note}</div>
  </div>
  <div class="two">
    <div class="panel"><h3 class="ct">Según la pieza que mueves</h3><p class="sub">errores graves por 100 jugadas</p>{charts.hbar_chart(piece_rows, max_v=ceiling, label_w=64)}</div>
    <div class="panel"><h3 class="ct">Lectura</h3><ul class="reading">{notes}</ul></div>
  </div>
  <div class="panel wide"><h3 class="ct">Dónde se concentran los errores graves</h3>
    <p class="sub">errores graves por 100 jugadas, según la fase y el estado de la posición (las {len(d.games)} partidas)</p>
    {self._heatmap()}
    <p class="note">{esc(self._heat_reading())}</p>
  </div>
</section>"""

    def strengths(self) -> str:
        d, n = self.d, self.n
        tiles = "".join(
            f"<div class='mini'><div class='mini-v'>{esc(t.value)}</div><div class='mini-l'>{esc(t.label)}</div><p>{esc(t.text)}</p></div>"
            for t in n.strengths
        )
        comeback = ""
        if d.comeback:
            analysis = d.comeback["analysis"]
            outcome = "ganaste" if d.comeback["result"] == "win" else "no perdiste"
            note = f"<p class='note'>{esc(n.comeback_note)}</p>" if n.comeback_note else ""
            comeback = f"""
  <div class="panel wide"><h3 class="ct">Una remontada: {esc(self._game_label(analysis))}</h3>
    <p class="sub">probabilidad de ganar (%) tras cada jugada; llegaste a {num(d.comeback['min_win_percent'])} % y {outcome}</p>
    {charts.curve_panel(player_curve(analysis), None, width=WIDE, height=190)}{note}
  </div>"""
        best = d.best_games
        wins = sum(g["result"] == "win" for g in best)
        whites = sum(g["color"] == "white" for g in best)
        rows = [dict(label=f"{g['opponent']} · {RESULT_WORDS.get(g['result'], 'sin resultado')}", value=g["accuracy"],
                     color={"win": BLUE, "loss": RED}.get(g["result"], NEUTRAL)) for g in best]
        return f"""
<section class="page">
  <h2 class="section first">Lo rescatable</h2>
  <div class="grid3">{tiles}</div>{comeback}
  <div class="panel wide"><h3 class="ct">Tus {len(best)} partidas más limpias</h3>
    <p class="sub">precisión por partida (0–100); {wins} de {len(best)} fueron victorias y {whites} de {len(best)} las jugaste con blancas</p>
    {charts.hbar_chart(rows, width=WIDE, label_w=170, max_v=108)}
  </div>
</section>"""

    def improvement(self, index: int) -> str:
        imp = self.n.improvements[index]
        cards = []
        for example in imp.examples:
            analysis = self._find_game(example.game)
            move = next((m for m in analysis["moves"]
                         if m["move_number"] == example.move_number and m["color"] == example.color), None)
            if move is None:
                raise ExampleError(f"Ejemplo '{example.game}': no existe la jugada {example.move_number} ({example.color}).")
            cards.append(board_card(analysis, move, example.title or self._game_label(analysis), example.text))
        checklist = ""
        if imp.checklist:
            steps = "".join(
                f"<div><span class='rn'>{i}</span><b>{esc(step.title)}</b><p>{esc(step.text)}</p></div>"
                for i, step in enumerate(imp.checklist.steps, 1)
            )
            note = f"<p class='note'>{esc(imp.checklist.note)}</p>" if imp.checklist.note else ""
            checklist = (f"<h3 class='ct tbl-h'>{esc(imp.checklist.title)}</h3>"
                         f"<div class='routine' style='grid-template-columns:repeat({len(imp.checklist.steps)},1fr)'>{steps}</div>{note}")
        return f"""
<section class="page">
  <h2 class="section first"><span class="num">{index + 1}</span>{esc(imp.title)}</h2>
  <div class="facts">
    <div><b>Síntoma</b><span>{esc(imp.symptom)}</span></div>
    <div><b>Causa probable</b><span>{esc(imp.cause)}</span></div>
    <div><b>Principio</b><span>{esc(imp.principle)}</span></div>
  </div>
  <div class="two boards">{''.join(cards)}</div>{checklist}
</section>"""

    def decisive(self) -> str:
        d = self.d
        rows = ""
        advantaged = 0
        forcing = 0
        for item in d.critical:
            analysis, move = item["analysis"], item["move"]
            advantaged += move["win_before"] >= ADVANTAGE_PERCENT
            forcing += bool(move["is_capture"] or move["gives_check"] or move["piece"] == "pawn")
            dots = "." if move["color"] == "white" else "..."
            flag = {"allowed_mate": "mate permitido", "loses_material": "pierde material", "missed_mate": "mate no visto"}.get(
                (move["flags"] or [""])[0], "")
            chip = f"<span class='chip'>{flag}</span>" if flag else ""
            rows += (
                f"<tr><td>{esc(self._opponent(analysis))}</td><td>{move['move_number']}{dots}</td>"
                f"<td><b class='bad-t'>{esc(move['san'])}</b> <span class='arrow-t'>→</span> <b class='ok-t'>{esc(move['best_san'])}</b></td>"
                f"<td class='bar'><span class='mb red' style='width:{move['win_loss']}%'></span><em>{num(move['win_loss'])}</em></td>"
                f"<td class='r'>{esc(move['eval_before'].replace('.', ','))} → {esc(move['eval_after'].replace('.', ','))}</td><td>{chip}</td></tr>"
            )
        total = len(d.critical)
        intro = (f"En {advantaged} de los {total} tenías ventaja (≥ {ADVANTAGE_PERCENT:.0f} % de probabilidad de ganar) antes de la jugada; "
                 f"en {forcing} de {total} fue una captura, un jaque o un movimiento de peón.")
        curves = "".join(
            f"<div><div class='cp-t'>{esc(self._opponent(i['analysis']))} · {i['move']['move_number']}"
            f"{'.' if i['move']['color'] == 'white' else '...'}{esc(i['move']['san'])}{MARKS.get(i['move']['classification'], '')}</div>"
            f"{charts.curve_panel(player_curve(i['analysis']), i['move']['ply'])}</div>"
            for i in d.curve_games
        )
        curves_panel = ""
        if curves:
            curves_panel = (f"<div class='panel wide'><h3 class='ct'>Las jugadas más caras en su partida</h3>"
                            f"<p class='sub'>tu probabilidad de ganar (%) tras cada jugada; la línea roja marca el error</p>"
                            f"<div class='three'>{curves}</div></div>")
        reached = d.reached_high
        total_reached = sum(reached.values())
        outcome_panel = ""
        if total_reached:
            extra = f" y {d.reached_high_time_losses} de ellas fueron derrotas por tiempo" if d.reached_high_time_losses else ""
            outcome_panel = (f"<div class='panel wide'><h3 class='ct'>Partidas en las que llegaste a ≥ {HIGH_WIN_PERCENT:.0f} % de probabilidad de ganar</h3>"
                             f"<p class='sub'>{plural(total_reached, 'partida')}; {reached['loss'] + reached['draw']} no las ganaste{extra}</p>"
                             f"{charts.outcome_bar(reached['win'], reached['draw'], reached['loss'])}</div>")
        return f"""
<section class="page">
  <h2 class="section first">Los {total} momentos más caros</h2>
  <p class="sub lead2">{esc(intro)}</p>
  <table class="tbl compact">
    <thead><tr><th>Rival</th><th>Jugada</th><th>Jugaste → mejor</th><th>Caída (puntos de prob.)</th><th class="r">Evaluación</th><th>Etiqueta</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <div class="gap"></div>{curves_panel}{outcome_panel}
</section>"""

    def openings_plan(self) -> str:
        d, n = self.d, self.n
        notes = "".join(f"<li>{esc(note)}</li>" for note in n.opening_notes)
        lead = ("Rendimiento por apertura" if d.opening_named
                else "Rendimiento por primeras jugadas (aproximación)")
        explain = ""
        if not d.opening_named:
            explain = ("<p class='sub'>El PGN no trae los headers ECO ni Opening, así que no hay rendimiento por apertura con nombre. "
                       "Se agrupó por primeras jugadas, como aproximación.</p>")
        table = "".join(
            f"<tr><td>{esc(r['label'])}</td><td>{esc(r['color'])}</td><td class='r'>{r['games']}</td>"
            f"<td class='r'>{r['record']['wins']}-{r['record']['draws']}-{r['record']['losses']}</td>"
            f"<td class='bar'><span class='mb' style='width:{r['score'] or 0}%'></span><em>{num(r['score'])} %</em></td>"
            f"<td class='r'>{num(r['accuracy'])}</td><td class='r b'>{num(r['severe'])}</td></tr>"
            for r in d.opening_rows
        )
        small = ""
        if any(r["games"] < 3 for r in d.opening_rows):
            small = "<p class='note'>Hay subgrupos de menos de 3 partidas: tómalos como indicios.</p>"
        bullets = f"<ul class='reading'>{notes}</ul>" if notes else ""
        plan_rows = ""
        for i, item in enumerate(n.plan, 1):
            top = max(item.now, item.goal, 0.001) * 1.15
            plan_rows += f"""
    <div class="plan-row"><div class="plan-n">{i}</div>
      <div class="plan-b"><div class="plan-t">{esc(item.task)}</div>
        <div class="track-wrap"><div class="track"><span class="fill" style="width:{item.now / top * 100:.1f}%"></span><span class="goal" style="left:{item.goal / top * 100:.1f}%"></span></div>
        <div class="plan-m"><b>{esc(item.metric)}</b> · {esc(item.label)}</div></div></div></div>"""
        return f"""
<section class="page">
  <h2 class="section first">Aperturas</h2>
  {bullets}{explain}
  <h3 class="ct tbl-h">{lead}</h3>
  <table class="tbl compact">
    <thead><tr><th>Apertura</th><th>Color</th><th class="r">Partidas</th><th class="r">V-T-D</th><th>Puntaje</th><th class="r">Precisión apertura</th><th class="r">Errores graves / 100</th></tr></thead>
    <tbody>{table}</tbody>
  </table>
  {small}
  <h2 class="section">Plan de entrenamiento</h2>
  <p class="sub lead2">La barra muestra dónde estás hoy; la marca vertical, la meta.</p>
  <div class="plan">{plan_rows}</div>
</section>"""

    def _auto_advisories(self) -> list[Advisory]:
        d, s = self.d, self.d.stats
        out = [Advisory("Muestra",
                        f"{plural(len(d.games), 'partida')} en {plural(max(d.n_days, 1), 'día')}: alcanza para identificar patrones de error, "
                        "no para hablar de evolución. Los subgrupos pequeños se leen como indicios.")]
        if d.bots:
            share = 100 * len(d.bots.analyses) / len(d.games)
            out.append(Advisory("Bots", f"{len(d.bots.analyses)} de {len(d.games)} partidas ({num(share, 0)} %) son contra bots. Mezclarlas con las de "
                                "humanos infla la precisión general; por eso el reporte separa ambos grupos."))
        if not s["time_management"]["moves_with_clock"]:
            out.append(Advisory("Reloj", "El PGN no trae [%clk]: no se puede medir si los errores aumentan con poco tiempo."))
        if not d.opening_named:
            out.append(Advisory("Aperturas", "El PGN no trae ECO ni Opening. La agrupación por primeras jugadas es una aproximación; no son aperturas con nombre."))
        depths = ", ".join(sorted(d.depths))
        shallow = len(d.depths) == 1 and next(iter(d.depths)).isdigit() and int(next(iter(d.depths))) < DEFAULT_DEPTH
        out.append(Advisory("Profundidad del motor",
                            f"El análisis se hizo a profundidad {depths}"
                            + (f", menor que el valor por defecto ({DEFAULT_DEPTH})" if shallow else "")
                            + ". En posiciones muy tácticas la evaluación puede variar."))
        out.append(Advisory("Posiciones decididas", "Cuando la partida ya está muy ganada o perdida, la curva de probabilidad de ganar se aplana "
                            "y las tasas de error bajan algo sin que hayas jugado mejor."))
        if s["games_skipped_player_not_found"]:
            out.append(Advisory("Partidas omitidas", f"{len(s['games_skipped_player_not_found'])} partidas no se incluyeron porque el jugador no aparece en los headers."))
        parse_errors = sum(1 for a in d.games if a["parse_errors"])
        if parse_errors:
            out.append(Advisory("PGN con errores", f"{plural(parse_errors, 'partida')} tenía jugadas ilegales y se analizó hasta la última válida."))
        return out

    def closing(self) -> str:
        advisories = self._auto_advisories() + list(self.n.warnings)
        cards = "".join(f"<div class='warn'><b>{esc(a.title)}</b><p>{esc(a.text)}</p></div>" for a in advisories)
        thresholds = next(iter(self.d.games))["thresholds"]
        step_html = esc(self.n.next_step) if self.n.next_step else (
            "Descarga tus próximas 20–30 partidas (idealmente con reloj), colócalas en <code>pgn/</code> "
            "y ejecuta <code>/analizar</code> y <code>/reporte</code> para comparar con este informe.")
        return f"""
<section class="page">
  <h2 class="section first">Advertencias y método</h2>
  <div class="warn-grid">{cards}</div>
  <h3 class="ct tbl-h">Cómo se mide</h3>
  <table class="tbl compact">
    <thead><tr><th>Clasificación de una jugada</th><th>Caída de la probabilidad de ganar</th></tr></thead>
    <tbody>
      <tr><td>Mejor / excelente / buena</td><td>jugada del motor / menos de {num(thresholds['excellent'], 0)} / menos de {num(thresholds['inaccuracy'], 0)} puntos porcentuales</td></tr>
      <tr><td>Imprecisión</td><td>de {num(thresholds['inaccuracy'], 0)} a {num(thresholds['mistake'], 0)} puntos</td></tr>
      <tr><td>Error</td><td>de {num(thresholds['mistake'], 0)} a {num(thresholds['blunder'], 0)} puntos</td></tr>
      <tr><td>Error grave</td><td>{num(thresholds['blunder'], 0)} puntos o más</td></tr>
    </tbody>
  </table>
  <p class="note">La evaluación de Stockfish se convierte a probabilidad de ganar con la curva de Lichess. "Errores graves" suma errores y errores graves.
  La precisión de la partida es la media simple de la precisión de sus jugadas (puede diferir ligeramente de la que muestra Lichess).</p>
  <div class="closing"><div class="closing-t">Siguiente paso</div><p>{step_html}</p></div>
</section>"""

    def all_pages(self) -> list[str]:
        pages = [self.cover(), self.overview(), self.style(), self.strengths()]
        pages += [self.improvement(i) for i in range(len(self.n.improvements))]
        pages += [self.decisive(), self.openings_plan(), self.closing()]
        return pages
