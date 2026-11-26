# Esquema del JSON de análisis (`schema_version` 1)

Un archivo por partida en `analysis/<game_id>.json`. Las evaluaciones `cp_*`/`eval_*` están en perspectiva de las blancas; `win_*`, `win_loss` y `cp_loss` están en perspectiva de quien movió.

```
game_id            "2026-01-10_fjcorreaa_vs_rival_ejemplo_5e5fb073"
source_file        nombre del PGN de origen
headers            Event, Site, Date, UTCDate, UTCTime, Round, White, Black, Result,
                   WhiteElo, BlackElo, TimeControl, Termination, Link (solo los presentes)
opening            { eco, name }  (de ECO/Opening o del slug de ECOUrl; puede ser null)
player             { name, color: "white"|"black"|null, result: "win"|"loss"|"draw"|null }
result             "1-0" | "0-1" | "1/2-1/2" | "*"
engine             { name, depth, movetime }
thresholds         { excellent, inaccuracy, mistake, blunder }   (puntos porcentuales)
parse_errors       [str]  jugadas ilegales u otros problemas del PGN
summary
  white / black    null o:
    moves, accuracy, acpl
    counts         { best, excellent, good, inaccuracy, mistake, blunder }
    phases         { opening|middlegame|endgame: { moves, accuracy, inaccuracy, mistake, blunder } }
    time           { has_clock_data, moves_below_threshold, errors_below_threshold }
  player_trajectory  { min_win_percent, max_win_percent } del jugador, o null
moves[]            una entrada por semijugada:
  ply, move_number, color, san, uci, fen_before
  phase            opening | middlegame | endgame
  piece            pawn | knight | bishop | rook | queen | king
  is_capture, gives_check
  eval_before, eval_after      texto ("+0.35", "#3", "#-2")
  cp_before, cp_after          centipeones (mate ≈ ±10000)
  win_before, win_after        % de ganar de quien movió
  win_loss                     caída en puntos porcentuales (≥ 0)
  cp_loss                      pérdida en centipeones (≥ 0)
  accuracy                     0–100 de la jugada
  classification               best | excellent | good | inaccuracy | mistake | blunder
  clock_seconds                segundos restantes tras la jugada, o null
  flags                        [missed_mate | allowed_mate | loses_material]
  best_san, best_uci, best_line[5]   solo si la jugada no fue best/excellent
  punishing_line[4], refutation_captures   solo en imprecisión/error/error grave
```

Notas:

- `game_id` = fecha + jugadores + hash de 8 caracteres de las jugadas; es estable, así que reanalizar el mismo PGN reutiliza el archivo.
- `stats` produce otro JSON (no tiene `moves`), con claves como `record`, `overall`, `by_phase`, `by_piece_moved`, `by_position_state` (`advantage` ≥65%, `equal`, `disadvantage` ≤35%), `tactical_flags`, `time_management`, `openings`, `blown_wins` (llegó a ≥80% y no ganó), `saved_games` (cayó a ≤20% y no perdió), `games` (serie cronológica) y `critical_moments`.
