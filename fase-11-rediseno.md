# Fase 11 · Rediseño de la competición (compromiso, salud, interacción y balance)

Documenta las mejoras implementadas en la competición grupal, las banderas que las
activan/desactivan, la compatibilidad con partidas guardadas y la calibración de
economía. Fuente canónica: `backend/app/competition/case.py`.

## 1. Bandera por mejora (`FEATURES`)

Todas viven en `case.py` y se pueden sobrescribir por experiencia generada
(`case_data["features"]`) o en el caso base.

| Bandera | Por defecto | Efecto |
|---|---|---|
| `round_learning_goals` | sí | Objetivo, evento y pregunta de debrief por ronda (`ROUND_CONFIG`). |
| `health_indicators` | sí | Semáforo verde ≥55 / amarillo 40–54 / rojo <40 y gradiente de riesgo. |
| `score_rebalance` | sí | Score 0.40 NPV · 0.20 seguridad · 0.15 reputación · 0.25 calibración. |
| `final_reflection` | sí | "Tres decisiones que cambiaría" + insignias enlazadas. |
| `early_interaction` | sí | Mercado T3, intercambios M2, estimaciones M4 y retención visible V2. |
| `causal_debrief` | sí | Cadena decisión → capacidad → riesgo → resultado por ronda. |
| `llm_narrative` | sí | Narrativa por ronda con LLM si está disponible; si inventa cifras, degrada a plantilla. |
| `economy_audit` | sí | Script `backend/simulate_balance.py` y reporte. |
| `false_signals` | sí | T2 · falso positivo determinista con revelado en el debrief. |
| `stage_specific_lines` | sí | Travesía 10 líneas, Minado 12 (Energía y Logística), Vuelta 5 visibles. |
| `alternative_tradeoffs` | sí | Alternativas B/C con trade-offs no monetarios. |
| `recoverable_damage` | sí | La explosión produce daño grave recuperable; nadie queda fuera. |

## 2. Configuración editable en `case.py`

- `ROUND_CONFIG`: 13 entradas (`learning_goal`, `event`, `debrief_question`).
- `STAGE_LINE_IDS` / `VISIBLE_STAGE_LINE_IDS`: listado activo y visible por etapa.
- `ALTERNATIVE_OPTIONS`: trade-offs B/C (proyección, deslizamiento, consenso, carga…).
- `SUPPLY_LOTS`, `INTERCHANGE_EFFECTS`, `PRODUCTION_ESTIMATE_NOISE`: interacción.
- `HEALTH_GREEN` / `HEALTH_YELLOW` / `GRAVE_DAMAGE_*`: salud y daño recuperable.
- `SCORE_WEIGHTS` / `LEGACY_SCORE_WEIGHTS`: marcador.
- `COST_SCALE`, `PRICE_BASE`, `ROCKET_YELLOW_MIN`: economía calibrada.

## 3. Compatibilidad e migración

- No hay migración de esquema: el estado vivo es `Competition.state_json` (JSON) y
  los campos nuevos se reconstruyen con defaults (`.get(..., valor)`).
- Partidas comenzadas antes del rediseño siguen cargando. Las consecuencias ya
  aplicadas (p. ej. una explosión histórica con `finished=True`) **no** se recalculan;
  las nuevas usan daño recuperable.
- Cambiar `SCORE_WEIGHTS` o `COST_SCALE` afecta al recálculo inmediato de ranking y
  costes de la partida en curso; es intencionado (calibración).
- Para restaurar un comportamiento antiguo, desactiva la bandera correspondiente
  (queda documentado en `FEATURES`).

## 4. Calibración de economía (Fase f)

`backend/simulate_balance.py` simula 200 partidas mixtas con tres grupos IA
(cautelosa / agresiva / oportunista) y **perfiles de estrés** (todo A/B/C y
aleatoria) con humanos sintéticos y ruido de predicción. Semillas fijas y sin BD.
Reporta por estrategia/perfil: deuda media, % con deuda, % con explosión/daño,
varianza de cada criterio e IC Wilson 95 % de victorias.

Reporte actual: `backend/reports/balance_latest.json` y `balance_latest.md`
(200 mixtas + 60 por perfil, semilla base 42):

| Métrica | cautious | aggressive | opportunist |
|---|---|---|---|
| Victorias (IC 95 %) | 39,0 % [32,5–45,9] | 21,0 % [15,9–27,2] | 40,0 % [33,5–46,9] |
| Score medio | 68,4 | 64,9 | 67,8 |
| % con deuda | 0 % | 0 % | 0 % |
| % daño grave | 0 % | **16,5 %** | 0 % |

Perfiles de estrés: todo A 43,3 % victorias con **deuda media 22,6 $M (38,3 %)**;
todo B 43,3 % sin deuda; todo C 0 % victorias con **100 % de daño grave**;
aleatoria 1,7 % con 26,7 % de daño.

Regenerar:

```bash
cd backend
python simulate_balance.py            # 200 mixtas + 60 por perfil, semilla 42
```

## 5. Archivos clave

- Motor: `backend/app/competition/{case,runtime,agents,experience,service}.py`.
- API: `backend/app/api/routes.py` (endpoints `/supply-market`, `/reflection`, `/reflections`).
- Tests: `tests/test_competition_rounds.py`, `test_stage_lines.py`,
  `test_health_damage.py`, `test_interaction.py`, `test_reflection_score.py`,
  `test_balance.py`.
- Vistas: `frontend/app/student/competition/page.js`, `frontend/app/teacher/competition/page.js`,
  `frontend/app/student/page.js` (pasaporte).
