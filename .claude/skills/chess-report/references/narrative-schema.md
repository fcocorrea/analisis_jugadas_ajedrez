# Esquema de la narrativa (`schema_version` 1)

JSON que acompaña al PDF. Los máximos son de caracteres y existen para que el texto quepa en la maqueta (el comando los valida y reporta todos los problemas juntos). Un ejemplo completo y válido: `reports/reporte_2026-11-26.narrative.json`.

```jsonc
{
  "schema_version": 1,

  "summary": {                       // portada: tres tarjetas, las tres obligatorias
    "strength": { "title": "≤70", "text": "≤240" },
    "weakness": { "title": "≤70", "text": "≤240" },
    "priority": { "title": "≤70", "text": "≤240" }
  },

  "scope_note": "≤260, opcional: aclaración bajo la tabla de composición (p. ej. ratings distintos)",
  "phase_note": "≤220, opcional: nota bajo el gráfico por fase",
  "state_note": "≤220, opcional: nota bajo el gráfico por estado de la posición",
  "style_notes": ["≤230 cada una", "2 a 5 viñetas del panel «Lectura»"],

  "strengths": [                     // 3 a 6 tarjetas de «Lo rescatable»
    { "value": "≤9 (ej. \"4,1\")", "label": "≤42", "text": "≤200" }
  ],
  "comeback_note": "≤260, opcional: nota bajo la curva de remontada",

  "improvements": [                  // 1 a 3, una página cada una
    {
      "title": "≤70",
      "symptom": "≤320",
      "cause": "≤220",
      "principle": "≤240",
      "examples": [                  // 1 a 2 tableros
        {
          "game": "fragmento del game_id que coincida con UNA sola partida (ej. \"scoots92\")",
          "move_number": 19,
          "color": "white",          // o "black": el color de quien movió
          "text": "≤320",
          "title": "≤60, opcional (por defecto: «vs. rival · fecha»)"
        }
      ],
      "checklist": {                 // opcional, se muestra bajo los tableros
        "title": "≤70",
        "steps": [ { "title": "≤24", "text": "≤80" } ],   // 2 a 4 pasos
        "note": "≤220, opcional"
      }
    }
  ],

  "opening_notes": ["≤260 cada una; 0 a 3 viñetas sobre aperturas"],

  "plan": [                          // 3 a 6 tareas medibles
    {
      "task": "≤170",
      "metric": "≤70",
      "now": 14.9,                   // valor actual (número)
      "goal": 12,                    // meta (número)
      "label": "≤60, ej. \"hoy 14,9 → meta < 12\""
    }
  ],

  "warnings": [ { "title": "≤40", "text": "≤340" } ],   // 0 a 4 extra; el PDF ya agrega las automáticas
  "next_step": "≤260, opcional (por defecto: cargar nuevas partidas y repetir /analizar y /reporte)"
}
```

## Reglas de los ejemplos

- La jugada debe existir (`move_number` + `color`) y tener una mejor alternativa registrada: elige una **imprecisión, error o error grave**. Una jugada que fue la del motor no se puede dibujar.
- El tablero se orienta con las piezas del alumno abajo y dibuja dos flechas: roja = lo que jugó, verde = la mejor jugada.
- En los textos usa notación algebraica (SAN) y cita solo variantes confirmadas con `probe`.

## Qué genera solo el PDF (no lo escribas)

Portada con KPIs y composición de la muestra, panorama con gráficos y tabla por ámbito, errores por fase/estado/pieza, mapa de calor fase × estado, tus partidas más limpias, remontada, momentos más caros con curvas, tabla de aperturas (con nombre si el PGN trae ECO/Opening; si no, por primeras jugadas), advertencias automáticas (muestra, bots, reloj, aperturas, profundidad, posiciones decididas) y la tabla de clasificación.
